import os
from odin.generator.rag_profile import RagProfile
from odin.generator.llm_client import GroqClient
from odin.knowledge_base.kb_config import KbConfig
from odin.knowledge_base.vector_db import ChromaVectorDB
from odin.knowledge_base.general_kb import GeneralKnowledgeBase
from odin.knowledge_base.personal_kb import PersonalKnowledgeBase
from odin.knowledge_base.knowledge_base import KnowledgeBase
from odin.ingestion.chunker import OverlapChunker
from odin.ingestion.embedding import SentenceTransformerEmbedding
from odin.ingestion.graph_strategy import NoGraphStrategy, GraphIndexingStrategy
from odin.ingestion.orchestrator import IngestionOrchestrator
from odin.interrogation.atomic_question_agent import AtomicQuestionAgent
from odin.interrogation.retriever import VectorRetriever, HybridRetriever
from odin.interrogation.reranking_agent import RerankingAgent
from odin.interrogation.orchestrator import QueryOrchestrator
from odin.config.config_repository import ConfigRepository, LocalConfigRepository, GitConfigRepository


class RagFactory:
    def __init__(self):
        self._knowledge_bases: dict[str, KnowledgeBase] = {}
        self._graph_strategies: dict[str, GraphIndexingStrategy] = {}
        self._vector_db = None
        self._personal_config = None

    def validate(self, profile: RagProfile) -> None:
        for required_field in ["organisation", "system_prompt"]:
            if not getattr(profile, required_field, None):
                raise ValueError(f"RagProfile manque le champ obligatoire : {required_field}")

    def build(self, profile_path: str) -> tuple[IngestionOrchestrator, QueryOrchestrator]:
        profile = RagProfile.load(profile_path)
        self.validate(profile)

        llm = GroqClient(api_key=os.environ["GROQ_KEY"], model=profile.llm_model)
        embedding_model = SentenceTransformerEmbedding(profile.embedding_model)

        self._vector_db = ChromaVectorDB(path="vector_db")

        general_config = KbConfig(graph=profile.get_kb_config("general").graph)
        self._personal_config = KbConfig(graph=profile.get_kb_config("personal").graph)

        general_kb = GeneralKnowledgeBase(config=general_config, vector_db=self._vector_db)
        self._knowledge_bases["general"] = general_kb
        self._graph_strategies["general"] = NoGraphStrategy()

        chunker = OverlapChunker()
        config_repo = self._build_config_repo(profile)


        ingestion_orchestrator = IngestionOrchestrator(
            chunker=chunker,
            embedding_model=embedding_model,
            graph_strategies=self._graph_strategies,
            knowledge_bases=self._knowledge_bases,
            config_repo=config_repo,
        )

        atomic_question_agent = AtomicQuestionAgent(llm=llm, prompt_path="prompts/atomic_question_agent.txt")
        vector_retriever = VectorRetriever(embedding_model=embedding_model)
        hybrid_retriever = HybridRetriever(
            vector_retriever=vector_retriever,
            knowledge_bases=self._knowledge_bases,
        )
        reranking_agent = RerankingAgent(llm=llm, prompt_path="prompts/reranking_agent.txt")

        query_orchestrator = QueryOrchestrator(
            llm=llm,
            atomic_question_agent=atomic_question_agent,
            hybrid_retriever=hybrid_retriever,
            reranking_agent=reranking_agent,
            system_prompt_path=profile.system_prompt,
        )

        return ingestion_orchestrator, query_orchestrator

    def _build_config_repo(self, profile: RagProfile) -> ConfigRepository:
        github_token = os.environ.get("GITHUB_TOKEN")
        github_owner = os.environ.get("GITHUB_OWNER")
        if github_token and github_owner:
            return GitConfigRepository(
                rag_id=profile.organisation,
                odin_version=profile.odin_version,
                chunking=profile.chunking,
                github_token=github_token,
                github_owner=github_owner,
            )
        return LocalConfigRepository(
            rag_id=profile.organisation,
            odin_version=profile.odin_version,
            chunking=profile.chunking,
        )

    def get_or_create_personal_kb(self, user_id: str) -> PersonalKnowledgeBase:
        kb_id = f"perso_{user_id}"
        if kb_id not in self._knowledge_bases:
            kb = PersonalKnowledgeBase(user_id=user_id, config=self._personal_config, vector_db=self._vector_db)
            self._knowledge_bases[kb_id] = kb
            self._graph_strategies[kb_id] = NoGraphStrategy()
        return self._knowledge_bases[kb_id]
