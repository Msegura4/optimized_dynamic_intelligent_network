from abc import ABC, abstractmethod
from sentence_transformers import SentenceTransformer


class EmbeddingModel(ABC):
    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        pass


class DistiluseEmbedding(EmbeddingModel):
    def __init__(self):
        self.model = SentenceTransformer("distiluse-base-multilingual-cased-v2")

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, normalize_embeddings=True).tolist()
