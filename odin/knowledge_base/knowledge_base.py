from abc import ABC
from odin.knowledge_base.kb_config import KbConfig
from odin.knowledge_base.vector_db import VectorDB


class KnowledgeBase(ABC):
    def __init__(self, kb_id: str, config: KbConfig, vector_db: VectorDB):
        self.kb_id = kb_id
        self.config = config
        self.vector_db = vector_db

    def index(self, chunks: list[str], embeddings: list[list[float]], metadatas: list[dict]) -> None:
        self.vector_db.add(self.kb_id, chunks, embeddings, metadatas)

    def search(self, embedding: list[float], top_k: int = 20) -> tuple[list[str], list[dict]]:
        return self.vector_db.query(self.kb_id, embedding, top_k)
