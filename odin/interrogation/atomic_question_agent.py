import json
from odin.generator.agent import Agent
from odin.generator.llm_client import LLMClient


class AtomicQuestionAgent(Agent):
    def __init__(self, llm: LLMClient, prompt_path: str):
        super().__init__(llm)
        self.prompt_path = prompt_path

    def split_question(self, question: str) -> dict:
        response = self.llm.complete(
            messages=[
                {"role": "system", "content": self.read_file(self.prompt_path)},
                {"role": "user", "content": question},
            ],
            response_format={"type": "json_object"},
        )
        return json.loads(response)
