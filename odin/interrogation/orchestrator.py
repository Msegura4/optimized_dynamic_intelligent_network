from odin.generator.agent import Agent
from odin.generator.llm_client import LLMClient
from odin.interrogation.atomic_question_agent import AtomicQuestionAgent
from odin.interrogation.retriever import HybridRetriever
from odin.interrogation.reranking_agent import RerankingAgent


class QueryOrchestrator:
    def __init__(
        self,
        llm: LLMClient,
        atomic_question_agent: AtomicQuestionAgent,
        hybrid_retriever: HybridRetriever,
        reranking_agent: RerankingAgent,
        system_prompt_path: str,
    ):
        self.llm = llm
        self.atomic_question_agent = atomic_question_agent
        self.hybrid_retriever = hybrid_retriever
        self.reranking_agent = reranking_agent
        self.system_prompt_path = system_prompt_path

    def ask(self, question: str, user_id: str) -> str:
        result = self.atomic_question_agent.split_question(question)
        questions = result.get("questions", [question])
        entities = result.get("entities", [])

        chunks, metadatas = self.hybrid_retriever.retrieve(questions, entities, user_id)
        useful_chunks, useful_metadatas = self.reranking_agent.filter_sources(question, chunks, metadatas)

        system_prompt = Agent.read_file(self.system_prompt_path)
        system_prompt = system_prompt.replace("{{CHUNKS}}", "\n\n".join(useful_chunks))

        return self.llm.complete(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ]
        )
