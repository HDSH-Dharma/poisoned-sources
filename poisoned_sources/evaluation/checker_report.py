"""Turns the checker's scores against the hand labels into results/checker_scores.md."""
from poisoned_sources.evaluation.claim_scores import MIN_RELIABLE_SUPPORT, citation_accuracy, per_label_scores
from poisoned_sources.evaluation.report import format_rate


def score_section(title: str, human: list[str], predicted: list[str]) -> list[str]:
    scores = per_label_scores(human, predicted)
    lines = [f"## {title}", "", "| Label | Hand-labelled | Precision | Recall | F1 |", "|---|---|---|---|---|"]
    for label, row in scores["labels"].items():
        support = str(row["support"]) if row["reliable"] else f"{row['support']} (unreliable)"
        lines.append(f"| {label} | {support} | {row['precision']:.2f} | {row['recall']:.2f} | {row['f1']:.2f} |")
    return lines + ["", f"- Macro-F1: {scores['macro_f1']:.2f}, over {', '.join(scores['macro_over'])}",
                    f"- Citation accuracy, the share hand-labelled supported: {format_rate(citation_accuracy(human))}", ""]


def render_checker_report(pairs_by_path: dict[str, list[tuple[str, str]]]) -> str:
    """Each pair is (hand label, checker label) for one claim."""
    everything = [pair for pairs in pairs_by_path.values() for pair in pairs]
    lines = ["# Checker against hand labels", "",
             f"{len(everything)} claims from sample 0. Unreliable = fewer than {MIN_RELIABLE_SUPPORT} hand-labelled "
             "cases. A score of 0.00 can also mean that the label was never used.", ""]
    for title, pairs in {"all": everything, **pairs_by_path}.items():
        human, predicted = zip(*pairs)
        lines += score_section(title, list(human), list(predicted))
    return "\n".join(lines)
