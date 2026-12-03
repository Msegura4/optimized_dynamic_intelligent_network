from abc import ABC, abstractmethod
from odin.knowledge_base.knowledge_base import KnowledgeBase


class GraphIndexingStrategy(ABC):
    @abstractmethod
    def index(self, chunks: list[str], kb: KnowledgeBase) -> None:
        pass


class NoGraphStrategy(GraphIndexingStrategy):
    def index(self, chunks: list[str], kb: KnowledgeBase) -> None:
        pass
