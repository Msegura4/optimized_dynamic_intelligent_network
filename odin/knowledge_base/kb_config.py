from dataclasses import dataclass
from typing import Literal


@dataclass
class KbConfig:
    graph: Literal["none", "full"] = "none"
