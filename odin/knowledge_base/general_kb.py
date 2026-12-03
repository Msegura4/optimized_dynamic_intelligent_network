from odin.knowledge_base.knowledge_base import KnowledgeBase
from odin.knowledge_base.kb_config import KbConfig
from odin.knowledge_base.vector_db import VectorDB


class GeneralKnowledgeBase(KnowledgeBase):
    def __init__(self, config: KbConfig, vector_db: VectorDB):
        super().__init__(kb_id="general", config=config, vector_db=vector_db)
