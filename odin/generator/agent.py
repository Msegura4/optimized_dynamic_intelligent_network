from abc import ABC
from odin.generator.llm_client import LLMClient


class Agent(ABC):
    def __init__(self, llm: LLMClient):
        self.llm = llm

    @staticmethod
    def read_file(file_path: str) -> str:
        with open(file_path, "r") as file:
            return file.read()
