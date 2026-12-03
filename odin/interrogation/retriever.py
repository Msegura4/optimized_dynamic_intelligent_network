from abc import ABC, abstractmethod
from odin.knowledge_base.knowledge_base import KnowledgeBase
from odin.ingestion.embedding import EmbeddingModel


class Retriever(ABC):
    @abstractmethod
    def retrieve(self, questions: list[str], kb: KnowledgeBase) -> tuple[list[str], list[dict]]:
        pass


class VectorRetriever(Retriever):
    def __init__(self, embedding_model: EmbeddingModel, top_k: int = 20):
        self.embedding_model = embedding_model
        self.top_k = top_k

    def retrieve(self, questions: list[str], kb: KnowledgeBase) -> tuple[list[str], list[dict]]:
        all_chunks = []
        all_metadatas = []
        for question in questions:
            embedding = self.embedding_model.embed([question])[0]
            chunks, metadatas = kb.search(embedding, self.top_k)
            all_chunks.extend(chunks)
            all_metadatas.extend(metadatas)
        return all_chunks, all_metadatas


class HybridRetriever:
    def __init__(
        self,
        vector_retriever: VectorRetriever,
        knowledge_bases: dict[str, KnowledgeBase],
        quota_per_kb: int = 10,
    ):
        self.vector_retriever = vector_retriever
        self.knowledge_bases = knowledge_bases
        self.quota_per_kb = quota_per_kb

    def retrieve(self, questions: list[str], entities: list[str], user_id: str) -> tuple[list[str], list[dict]]:
        all_chunks = []
        all_metadatas = []

        kb_ids = ["general"]
        personal_kb_id = f"perso_{user_id}"
        if personal_kb_id in self.knowledge_bases:
            kb_ids.append(personal_kb_id)

        for kb_id in kb_ids:
            kb = self.knowledge_bases[kb_id]
            chunks, metadatas = self.vector_retriever.retrieve(questions, kb)
            chunks = chunks[:self.quota_per_kb]
            metadatas = metadatas[:self.quota_per_kb]
            for metadata in metadatas:
                metadata["source"] = kb_id
            all_chunks.extend(chunks)
            all_metadatas.extend(metadatas)

        return all_chunks, all_metadatas
