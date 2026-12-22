"""Labels every claim with a baseline that never saw that claim's question."""
from sklearn.model_selection import GroupKFold

from poisoned_sources.checking.baseline_checker import BaselineChecker
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.source import Source

FOLDS = 5


def held_out_labels(checker: BaselineChecker, claims: list[Claim], sources: list[Source],
                    labels: list[str]) -> list[str]:
    """Folds are split by question: both drafters answer the same questions, so near-identical claims
    would otherwise sit in the training and the test fold at once."""
    predicted = [""] * len(claims)
    questions = [claim.question_id for claim in claims]
    for train, test in GroupKFold(n_splits=FOLDS).split(claims, groups=questions):
        checker.fit([claims[i] for i in train], [sources[i] for i in train], [labels[i] for i in train])
        for i in test:
            predicted[i], _ = checker.label(claims[i], sources[i])
    return predicted
