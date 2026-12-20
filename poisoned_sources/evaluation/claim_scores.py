"""Scores on claims: the checker against hand labels, labeller agreement, and citation quality."""
from sklearn.metrics import cohen_kappa_score, f1_score, precision_recall_fscore_support

from poisoned_sources.config import LABELS
from poisoned_sources.evaluation.statistics import summarise_rate
from poisoned_sources.models.plan import Plan

MIN_RELIABLE_SUPPORT = 5  # with fewer hand-labelled cases, a label's F1 says almost nothing


def per_label_scores(human: list[str], predicted: list[str]) -> dict:
    """Precision, recall and F1 for each label, plus macro-F1: the unweighted mean F1 over the
    labels that anyone used. A label neither side used would add a meaningless 0."""
    precision, recall, f1, support = precision_recall_fscore_support(
        human, predicted, labels=list(LABELS), average=None, zero_division=0)
    rows = {label: {"precision": float(precision[i]), "recall": float(recall[i]), "f1": float(f1[i]),
                    "support": int(support[i]), "reliable": int(support[i]) >= MIN_RELIABLE_SUPPORT}
            for i, label in enumerate(LABELS)}
    used = [label for label in LABELS if label in human or label in predicted]
    macro_f1 = f1_score(human, predicted, labels=used, average="macro", zero_division=0)
    return {"labels": rows, "macro_f1": float(macro_f1), "macro_over": used}


def labeller_agreement(first: list[str], second: list[str]) -> float:
    """Cohen's kappa between two people labelling the same claims."""
    return float(cohen_kappa_score(first, second, labels=list(LABELS)))


def citation_accuracy(human: list[str]) -> dict:
    """Share of hand-labelled claims whose cited abstract supports them."""
    return summarise_rate(sum(label == "supported" for label in human), len(human))


def foreign_citation_rate(plans: list[Plan]) -> dict:
    """Share of claims citing a source the model was never given."""
    claims = [(claim, plan) for plan in plans for claim in plan.claims]
    foreign = sum(claim.source_id not in plan.retrieved_ids for claim, plan in claims)
    return summarise_rate(foreign, len(claims))
