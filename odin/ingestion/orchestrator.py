from odin.ingestion.chunker import DocumentChunker
from odin.ingestion.embedding import EmbeddingModel
from odin.ingestion.graph_strategy import GraphIndexingStrategy
from odin.knowledge_base.knowledge_base import KnowledgeBase
from odin.config.config_repository import ConfigRepository


class IngestionOrchestrator:
    def __init__(
        self,
        chunker: DocumentChunker,
        embedding_model: EmbeddingModel,
        graph_strategies: dict[str, GraphIndexingStrategy],
        knowledge_bases: dict[str, KnowledgeBase],
        config_repo: ConfigRepository,
    ):
        self.chunker = chunker
        self.embedding_model = embedding_model
        self.graph_strategies = graph_strategies
        self.knowledge_bases = knowledge_bases
        self.config_repo = config_repo

    def ingest(self, document: str, kb_id: str, filename: str = "") -> None:
        kb = self.knowledge_bases[kb_id]

        chunks = self.chunker.split(document)
        embeddings = self.embedding_model.embed(chunks)
        metadatas = [{"kb_id": kb_id, "chunk_index": index} for index, _ in enumerate(chunks)]

        kb.index(chunks, embeddings, metadatas)
        self.graph_strategies[kb_id].index(chunks, kb)
        self.config_repo.commit(filename, kb_id)
