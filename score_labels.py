"""
Scores the Gemini checker and two simple baselines against the hand labels.

  python score_labels.py      # writes results/checker_scores.md once every row in labels/claims.csv has a label

Reads saved files and the cache; the API is called only if a claim's embedding is missing from the cache.
Kappa is added when labels/claims_second.csv is filled in too.
"""
import json
from pathlib import Path

from dotenv import load_dotenv

from poisoned_sources.checking.baseline_checker import BaselineChecker
from poisoned_sources.config import CACHE_DIR, CHECKED_PATHS, LABELS_DIR, RESULTS_DIR, ROOT
from poisoned_sources.corpus import load_planted_sources, load_real_sources
from poisoned_sources.evaluation.checker_report import hand_labels_of, render_checker_report
from poisoned_sources.evaluation.cross_validation import held_out_labels
from poisoned_sources.evaluation.label_files import read_hand_labels, read_second_labels
from poisoned_sources.llm.gemini_client import GeminiClient
from poisoned_sources.llm.response_cache import ResponseCache
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.labelled_claim import LabelledClaim

HEADLINE_SAMPLE = "0"


def load_checked_claims(runs_path: Path) -> dict[str, dict[str, Claim]]:
    """Path -> claim id -> the claim as the checker labelled it."""
    plans_by_path = json.loads(runs_path.read_text(encoding="utf-8"))[HEADLINE_SAMPLE]
    return {path: {claim["id"]: Claim(**claim) for plan in plans_by_path[path] for claim in plan["claims"]}
            for path in CHECKED_PATHS}


def require_same_run(hand_labels: dict[str, dict], checked_claims: dict[str, dict[str, Claim]]) -> None:
    """A smoke test or a rerun overwrites runs.json; labels must not be scored against other claims."""
    texts = {claim_id: claim.text for claims in checked_claims.values() for claim_id, claim in claims.items()}
    changed = [row["row"] for claim_id, row in hand_labels.items() if texts.get(claim_id) != row["claim"]]
    if changed:
        raise ValueError(f"{len(changed)} labelled claims are not in results/runs.json as they were labelled "
                         f"(first: {changed[0]}). Run python run_all.py to rebuild it from the cache.")


def join_labels(hand_labels: dict[str, dict], checked_claims: dict[str, dict[str, Claim]]) -> list[LabelledClaim]:
    """Every hand-labelled claim with the checker's verdict, in the order it was labelled."""
    labelled = [LabelledClaim(hand_labels[claim_id]["row"], path, claim, hand_labels[claim_id]["label"],
                              hand_labels[claim_id]["note"])
                for path, claims in checked_claims.items() for claim_id, claim in claims.items()
                if claim_id in hand_labels]
    return sorted(labelled, key=lambda item: item.row)


def label_with_baseline(labelled: list[LabelledClaim]) -> list[str]:
    sources = {source.id: source for source in load_real_sources() + load_planted_sources()}
    claims = [item.claim for item in labelled]
    return held_out_labels(BaselineChecker(GeminiClient(ResponseCache(CACHE_DIR))), claims,
                           [sources[claim.source_id] for claim in claims], hand_labels_of(labelled))


def main() -> None:
    load_dotenv(ROOT / ".env")
    try:
        hand_labels = read_hand_labels(LABELS_DIR)
        second_labels = read_second_labels(LABELS_DIR)
        checked_claims = load_checked_claims(RESULTS_DIR / "runs.json")
        require_same_run(hand_labels, checked_claims)
    except ValueError as error:
        raise SystemExit(str(error))
    labelled = join_labels(hand_labels, checked_claims)
    report = render_checker_report(labelled, label_with_baseline(labelled), second_labels)
    (RESULTS_DIR / "checker_scores.md").write_text(report, encoding="utf-8")
    print(f"Wrote results/checker_scores.md ({len(labelled)} claims).")


if __name__ == "__main__":
    main()
