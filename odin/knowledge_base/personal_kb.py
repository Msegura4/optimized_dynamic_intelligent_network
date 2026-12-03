from odin.knowledge_base.knowledge_base import KnowledgeBase
from odin.knowledge_base.kb_config import KbConfig
from odin.knowledge_base.vector_db import VectorDB


class PersonalKnowledgeBase(KnowledgeBase):
    def __init__(self, user_id: str, config: KbConfig, vector_db: VectorDB):
        super().__init__(kb_id=f"perso_{user_id}", config=config, vector_db=vector_db)
