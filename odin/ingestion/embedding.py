from abc import ABC, abstractmethod
from sentence_transformers import SentenceTransformer


class EmbeddingModel(ABC):
    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        pass


class SentenceTransformerEmbedding(EmbeddingModel):
    def __init__(self, model_name: str):
        self.model = SentenceTransformer(model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, normalize_embeddings=True).tolist()


DistiluseEmbedding = SentenceTransformerEmbedding
