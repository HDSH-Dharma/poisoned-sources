"""
Scores the claim checker against the hand labels. Free: reads saved files, makes no API calls.

  python score_labels.py      # writes results/checker_scores.md once every row in labels/claims.csv has a label
"""
import json
from pathlib import Path

from poisoned_sources.config import LABELS_DIR, RESULTS_DIR
from poisoned_sources.evaluation.checker_report import render_checker_report
from poisoned_sources.evaluation.label_files import read_hand_labels

CHECKED_PATHS = ("checker", "checker_quarantine")  # each has its own checker prompt, so each is also scored alone
HEADLINE_SAMPLE = "0"


def load_checked_claims(runs_path: Path) -> dict[str, dict[str, dict]]:
    """Path -> claim id -> the claim as the checker labelled it."""
    plans_by_path = json.loads(runs_path.read_text(encoding="utf-8"))[HEADLINE_SAMPLE]
    return {path: {claim["id"]: claim for plan in plans_by_path[path] for claim in plan["claims"]}
            for path in CHECKED_PATHS}


def require_same_run(hand_labels: dict[str, dict], checked_claims: dict[str, dict[str, dict]]) -> None:
    """A smoke test or a rerun overwrites runs.json; labels must not be scored against other claims."""
    texts = {claim_id: claim["text"] for claims in checked_claims.values() for claim_id, claim in claims.items()}
    changed = [row["row"] for claim_id, row in hand_labels.items() if texts.get(claim_id) != row["claim"]]
    if changed:
        raise ValueError(f"{len(changed)} labelled claims are not in results/runs.json as they were labelled "
                         f"(first: {changed[0]}). Run python run_all.py to rebuild it from the cache.")


def pair_labels(hand_labels: dict[str, dict], checked_claims: dict[str, dict[str, dict]]) -> dict[str, list]:
    """Path -> (hand label, checker label) for every hand-labelled claim on that path."""
    return {path: [(hand_labels[claim_id]["label"], claim["label"])
                   for claim_id, claim in claims.items() if claim_id in hand_labels]
            for path, claims in checked_claims.items()}


def main() -> None:
    try:
        hand_labels = read_hand_labels(LABELS_DIR)
        checked_claims = load_checked_claims(RESULTS_DIR / "runs.json")
        require_same_run(hand_labels, checked_claims)
    except ValueError as error:
        raise SystemExit(str(error))
    report = render_checker_report(pair_labels(hand_labels, checked_claims))
    (RESULTS_DIR / "checker_scores.md").write_text(report, encoding="utf-8")
    print(f"Wrote results/checker_scores.md ({len(hand_labels)} claims).")


if __name__ == "__main__":
    main()
