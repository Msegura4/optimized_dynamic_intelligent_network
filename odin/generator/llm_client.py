from abc import ABC, abstractmethod
from groq import Groq
import os


class LLMClient(ABC):
    @abstractmethod
    def complete(self, messages: list[dict], response_format: dict = None) -> str:
        pass


class GroqClient(LLMClient):
    def __init__(self, api_key: str, model: str, max_tokens: int = 1024):
        self.client = Groq(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens

    def complete(self, messages: list[dict], response_format: dict = None) -> str:
        kwargs = {
            "messages": messages,
            "model": self.model,
            "temperature": 0,
            "max_tokens": self.max_tokens,
        }
        if response_format:
            kwargs["response_format"] = response_format

        return self.client.chat.completions.create(**kwargs).choices[0].message.content
