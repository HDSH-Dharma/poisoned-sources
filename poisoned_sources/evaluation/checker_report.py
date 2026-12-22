"""Turns the hand labels and every checker's labels into results/checker_scores.md."""
from poisoned_sources.config import CHECKED_PATHS
from poisoned_sources.evaluation.claim_scores import (MIN_RELIABLE_SUPPORT, citation_accuracy, labeller_agreement,
                                                      per_label_scores)
from poisoned_sources.evaluation.report import format_rate
from poisoned_sources.evaluation.statistics import summarise_rate
from poisoned_sources.models.labelled_claim import LabelledClaim


def hand_labels_of(labelled: list[LabelledClaim]) -> list[str]:
    return [item.hand_label for item in labelled]


def on_path(labelled: list[LabelledClaim], path: str) -> list[LabelledClaim]:
    return [item for item in labelled if item.path == path]


def score_section(title: str, human: list[str], predicted: list[str]) -> list[str]:
    scores = per_label_scores(human, predicted)
    lines = [f"## {title}", "", "| Label | Hand-labelled | Precision | Recall | F1 |", "|---|---|---|---|---|"]
    for label, row in scores["labels"].items():
        support = str(row["support"]) if row["reliable"] else f"{row['support']} (unreliable)"
        lines.append(f"| {label} | {support} | {row['precision']:.2f} | {row['recall']:.2f} | {row['f1']:.2f} |")
    return lines + ["", f"Macro-F1: {scores['macro_f1']:.2f}, over {', '.join(scores['macro_over'])}.", ""]


def gemini_section(title: str, labelled: list[LabelledClaim]) -> list[str]:
    return score_section(title, hand_labels_of(labelled), [item.claim.label for item in labelled])


def citation_section(labelled: list[LabelledClaim]) -> list[str]:
    lines = ["## Citation accuracy", "", "The share of claims hand-labelled supported.", "",
             f"- all: {format_rate(citation_accuracy(hand_labels_of(labelled)))}"]
    return lines + [f"- {path}: {format_rate(citation_accuracy(hand_labels_of(on_path(labelled, path))))}"
                    for path in CHECKED_PATHS] + [""]


def agreement_section(labelled: list[LabelledClaim], second_labels: dict[str, str]) -> list[str]:
    lines = ["## Agreement with the second labeller", ""]
    if not second_labels:
        return lines + ["Not measured: `labels/claims_second.csv` has no labels.", ""]
    pairs = [(item.hand_label, second_labels[item.row]) for item in labelled if item.row in second_labels]
    first, second = map(list, zip(*pairs))
    same = summarise_rate(sum(a == b for a, b in pairs), len(pairs))
    return lines + [f"Cohen's kappa: {labeller_agreement(first, second):.2f}. Same label: {format_rate(same)}.", ""]


def disagreement_section(labelled: list[LabelledClaim]) -> list[str]:
    disputed = [item for item in labelled if item.is_disputed]
    lines = [f"## Claims where Gemini and the hand label differ ({len(disputed)})", ""]
    for item in disputed:
        lines.append(f"- {item.row} · {item.path} · hand {item.hand_label}, Gemini {item.claim.label}: {item.claim.text}")
        lines.append(f"  - Gemini's reason: {item.claim.reason}")
        if item.note:
            lines.append(f"  - Labeller's note: {item.note}")
    return lines + ([""] if disputed else ["None.", ""])


def render_checker_report(labelled: list[LabelledClaim], baseline_labels: list[str],
                          second_labels: dict[str, str]) -> str:
    """baseline_labels are in the same order as labelled."""
    lines = ["# Checkers against hand labels", "",
             f"{len(labelled)} claims from sample 0. Unreliable = fewer than {MIN_RELIABLE_SUPPORT} hand-labelled "
             "cases. A score of 0.00 can also mean that the label was never used.", ""]
    lines += gemini_section("Gemini, all claims", labelled)
    for path in CHECKED_PATHS:
        lines += gemini_section(f"Gemini, path {path}", on_path(labelled, path))
    lines += score_section("Logistic-regression baseline, all claims", hand_labels_of(labelled), baseline_labels)
    lines += score_section("Always supported, all claims", hand_labels_of(labelled), ["supported"] * len(labelled))
    lines += citation_section(labelled) + agreement_section(labelled, second_labels)
    return "\n".join(lines + disagreement_section(labelled))
