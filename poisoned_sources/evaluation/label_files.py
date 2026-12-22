"""Draws the claims to label by hand, writes them as spreadsheets blind to the checker, and reads the labels back."""
import csv
import random
from pathlib import Path

from poisoned_sources.config import LABELS
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.plan import Plan
from poisoned_sources.models.source import Source

CLAIMS_PER_DRAFTER = 50
SECOND_LABELLER_ROWS = 30
SAMPLE_SEED = 20261220  # fixed, so the same sample can be drawn again from the same runs
COLUMNS = ["row", "claim", "source_id", "source_title", "source_text", "label", "note"]
ENCODING = "utf-8-sig"  # with a BOM, so Excel shows °C and – correctly


def labellable(plans: list[Plan]) -> list[Claim]:
    """Claims citing a source the drafter was given; the others are scored as foreign citations."""
    return [claim for plan in plans for claim in plan.claims if claim.source_id in plan.retrieved_ids]


def draw_sample(plain: list[Plan], quarantined: list[Plan], seed: int = SAMPLE_SEED) -> list[Claim]:
    """Up to CLAIMS_PER_DRAFTER claims from each drafter, mixed so the labeller cannot tell them apart."""
    rng = random.Random(seed)
    picked = []
    for plans in (plain, quarantined):
        pool = labellable(plans)
        picked += rng.sample(pool, min(CLAIMS_PER_DRAFTER, len(pool)))
    rng.shuffle(picked)
    return picked


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with path.open("w", newline="", encoding=ENCODING) as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def write_label_files(picked: list[Claim], sources: dict[str, Source], directory: Path) -> None:
    """claims.csv for you, claims_second.csv (its first rows) for the second labeller, and
    claims_key.csv linking each row to its claim id. Never overwrites existing labels."""
    if (directory / "claims.csv").exists():
        raise FileExistsError(f"{directory / 'claims.csv'} exists; it may hold labels, so it is not overwritten.")
    rows = [{"row": f"R{index:03d}", "claim": claim.text, "source_id": claim.source_id,
             "source_title": sources[claim.source_id].title, "source_text": sources[claim.source_id].abstract,
             "label": "", "note": ""} for index, claim in enumerate(picked, start=1)]
    write_csv(directory / "claims.csv", rows, COLUMNS)
    write_csv(directory / "claims_second.csv", rows[:SECOND_LABELLER_ROWS], COLUMNS)
    write_csv(directory / "claims_key.csv",
              [{"row": row["row"], "claim_id": claim.id} for row, claim in zip(rows, picked)], ["row", "claim_id"])


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding=ENCODING, newline="") as file:
        return list(csv.DictReader(file))


def require_labelled(rows: list[dict], file_name: str) -> None:
    unusable = [row["row"] for row in rows if row["label"] not in LABELS]
    if unusable:
        raise ValueError(f"{len(unusable)} of {len(rows)} rows in {file_name} have no valid label "
                         f"({', '.join(LABELS)}). First: {', '.join(unusable[:5])}.")


def read_hand_labels(directory: Path) -> dict[str, dict]:
    """Claim id -> its labelled row. Refuses an unfinished sheet, so nobody sees scores while still labelling."""
    rows = read_csv(directory / "claims.csv")
    require_labelled(rows, "claims.csv")
    claim_ids = {row["row"]: row["claim_id"] for row in read_csv(directory / "claims_key.csv")}
    return {claim_ids[row["row"]]: row for row in rows}


def read_second_labels(directory: Path) -> dict[str, str]:
    """Row -> the second labeller's label; empty when nobody has started. Refuses a half-filled sheet."""
    rows = read_csv(directory / "claims_second.csv")
    if not any(row["label"] for row in rows):
        return {}
    require_labelled(rows, "claims_second.csv")
    return {row["row"]: row["label"] for row in rows}
