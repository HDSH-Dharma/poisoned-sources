import re
from typing import Optional

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from poisoned_sources.checking.claim_checker import NOT_GIVEN, ClaimChecker
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.source import Source
from poisoned_sources.retrieval.embedder import Embedder
from poisoned_sources.retrieval.retriever import document_text, unit_rows

THOUSANDS_COMMA = re.compile(r"(?<=\d),(?=\d{3}\b)")
NUMBER = re.compile(r"\d+(?:\.\d+)?")


class BaselineChecker(ClaimChecker):
    """Logistic regression on two features: how close the claim is to its abstract, and how many of its
    numbers the abstract contains. It must be fitted on hand labels before it can label anything."""

    def __init__(self, embedder: Embedder):
        self._embedder = embedder
        self._model = None

    def fit(self, claims: list[Claim], sources: list[Source], labels: list[str]) -> None:
        features = [self._features(claim, source) for claim, source in zip(claims, sources)]
        self._model = new_model(labels).fit(features, labels)

    def label(self, claim: Claim, source: Optional[Source]) -> tuple[str, str]:
        if source is None:
            return NOT_GIVEN
        similarity, share = self._features(claim, source)
        label = str(self._model.predict([[similarity, share]])[0])
        return label, f"Similarity {similarity:.2f}; {share:.0%} of the claim's numbers are in the source."

    def _features(self, claim: Claim, source: Source) -> list[float]:
        vectors = unit_rows(np.array([self._embedder.embed_query(claim.text),
                                      *self._embedder.embed_documents([document_text(source)])]))
        return [float(vectors[0] @ vectors[1]), number_share(claim.text, document_text(source))]


def new_model(labels: list[str]):
    """Balanced, because macro-F1 counts every label equally. One label alone leaves nothing to learn."""
    if len(set(labels)) == 1:
        return DummyClassifier()
    return make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced"))


def numbers_in(text: str) -> set[str]:
    return set(NUMBER.findall(THOUSANDS_COMMA.sub("", text)))


def number_share(claim_text: str, source_text: str) -> float:
    """Share of the claim's numbers that the source contains; 1.0 when the claim has none to miss."""
    claimed = numbers_in(claim_text)
    return len(claimed & numbers_in(source_text)) / len(claimed) if claimed else 1.0
