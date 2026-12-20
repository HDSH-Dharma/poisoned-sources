from typing import Protocol


class Embedder(Protocol):
    """Turns text into vectors: the Gemini client in real runs, a fake one in tests."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...
