from abc import ABC, abstractmethod
import uuid
import chromadb


class VectorDB(ABC):
    @abstractmethod
    def add(self, kb_id: str, chunks: list[str], embeddings: list[list[float]], metadatas: list[dict]) -> None:
        pass

    @abstractmethod
    def query(self, kb_id: str, embedding: list[float], top_k: int = 20) -> tuple[list[str], list[dict]]:
        pass


class ChromaVectorDB(VectorDB):
    def __init__(self, path: str):
        self.client = chromadb.PersistentClient(path=path)

    def add(self, kb_id: str, chunks: list[str], embeddings: list[list[float]], metadatas: list[dict]) -> None:
        collection = self.client.get_or_create_collection(kb_id)
        ids = [str(uuid.uuid4()) for _ in chunks]
        collection.add(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas)

    def query(self, kb_id: str, embedding: list[float], top_k: int = 20) -> tuple[list[str], list[dict]]:
        collection = self.client.get_collection(kb_id)
        results = collection.query(query_embeddings=[embedding], n_results=top_k)
        return results["documents"][0], results["metadatas"][0]
