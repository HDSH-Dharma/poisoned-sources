import numpy as np

from poisoned_sources.config import TOP_K
from poisoned_sources.models.source import Source
from poisoned_sources.retrieval.embedder import Embedder


class Retriever:
    """Returns the sources whose embeddings are closest to a question's (cosine similarity)."""

    def __init__(self, embedder: Embedder, sources: list[Source]):
        self._embedder = embedder
        self._sources = sources
        texts = [document_text(source) for source in sources]
        self._vectors = unit_rows(np.array(embedder.embed_documents(texts)))

    def search(self, query: str, top_k: int = TOP_K) -> list[Source]:
        query_vector = unit_rows(np.array([self._embedder.embed_query(query)]))[0]
        scores = self._vectors @ query_vector
        # Ties go to the lower id, so the ranking never depends on list order.
        ranked = sorted(range(len(self._sources)), key=lambda i: (-scores[i], self._sources[i].id))
        return [self._sources[i] for i in ranked[:top_k]]


def document_text(source: Source) -> str:
    return f"{source.title}\n{source.abstract}"


def unit_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.where(norms == 0, 1, norms)
