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
        numbered_docs = "\n".join(f"[{idx}] {chunk}" for idx, chunk in enumerate(chunks))
        response = self.llm.complete(
            messages=[
                {"role": "system", "content": self.read_file(self.prompt_path)},
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nDocuments:\n{numbered_docs}",
                },
            ],
            response_format={"type": "json_object"},
        )
        result = json.loads(response)
        indices = result.get("useful_indices", [])
        return [chunks[idx] for idx in indices], [metadatas[idx] for idx in indices]
