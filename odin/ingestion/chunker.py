from abc import ABC, abstractmethod


class DocumentChunker(ABC):
    @abstractmethod
    def split(self, text: str) -> list[str]:
        pass


class OverlapChunker(DocumentChunker):
    def __init__(self, chunk_size: int = 500, overlap: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, text: str) -> list[str]:
        chunks = []
        start = 0
        while start < len(text):
            end = start + self.chunk_size
            chunks.append(text[start:end])
            start += self.chunk_size - self.overlap
        return [chunk for chunk in chunks if chunk.strip()]
