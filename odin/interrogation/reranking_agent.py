import json
from odin.generator.agent import Agent
from odin.generator.llm_client import LLMClient


class RerankingAgent(Agent):
    def __init__(self, llm: LLMClient, prompt_path: str):
        super().__init__(llm)
        self.prompt_path = prompt_path

    def filter_sources(
        self, question: str, chunks: list[str], metadatas: list[dict]
    ) -> tuple[list[str], list[dict]]:
        response = self.llm.complete(
            messages=[
                {"role": "system", "content": self.read_file(self.prompt_path)},
                {
                    "role": "user",
                    "content": f"Question: {question}\nDocuments: {chunks}\nMetadatas: {metadatas}",
                },
            ],
            response_format={"type": "json_object"},
        )
        result = json.loads(response)
        return result["usefull_documents"], result["usefull_metadatas"]
