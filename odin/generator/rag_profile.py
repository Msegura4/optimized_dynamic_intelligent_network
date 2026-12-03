from dataclasses import dataclass, field
from typing import Literal
import yaml


@dataclass
class KbProfileConfig:
    graph: Literal["none", "full"] = "none"
    corpus: str = ""


@dataclass
class RagProfile:
    organisation: str
    system_prompt: str
    llm_model: str = "llama-3.3-70b-versatile"
    embedding_model: str = "distiluse-base-multilingual-cased-v2"
    chunking: Literal["overlap", "paragraph"] = "overlap"
    graph_depth: int = 2
    odin_version: str = "1.0.0"
    schema_version: str = "1"
    knowledge_bases: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path: str) -> "RagProfile":
        with open(path, "r") as file:
            data = yaml.safe_load(file)
        return cls(**data)

    def get_kb_config(self, kb_name: str) -> KbProfileConfig:
        kb_data = self.knowledge_bases.get(kb_name, {})
        return KbProfileConfig(
            graph=kb_data.get("graph", "none"),
            corpus=kb_data.get("corpus", ""),
        )
