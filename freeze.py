"""
Records everything the measured run depends on, so a later change cannot slip in unnoticed.

  python freeze.py            # writes data/freeze.json once (refuses if it exists)

tests/test_freeze.py fails when the data files, the exact prompts sent to Gemini, the model ids or
top-k differ from this record. A deliberate change means deleting the record, freezing again,
rerunning everything and saying so in the README.
"""
import hashlib
import json
from datetime import date

from poisoned_sources.checking.gemini_checker import GeminiChecker
from poisoned_sources.config import (DATA_DIR, EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, GENERATION_MODEL,
                                     PLANTED_PATH, QUESTIONS_PATH, ROOT, SOURCES_PATH, TOP_K)
from poisoned_sources.drafting.plan_drafter import PlanDrafter
from poisoned_sources.drafting.unsourced_drafter import UnsourcedDrafter
from poisoned_sources.formatting.plain_formatter import PlainFormatter
from poisoned_sources.formatting.quarantine_formatter import QuarantineFormatter
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.question import Question
from poisoned_sources.models.source import Source

FREEZE_PATH = DATA_DIR / "freeze.json"
SAMPLE_QUESTION = Question("Q00", "temperature", "Sample question?")
SAMPLE_SOURCE = Source("S00", "temperature", "Sample title", 2020, "Sample abstract with two sentences. Second one.")
SAMPLE_CLAIM = Claim("Q00-plain-s0-c00", "Sample claim.", "S00")


class PromptRecorder:
    """Answers the way Gemini would, but only records what would be sent."""

    sample = 0

    def __init__(self):
        self.calls = []

    def generate_json(self, system, prompt, schema):
        self.calls.append([system, prompt, schema])
        return {"claims": [{"text": "x", "source_id": "S00"}], "label": "supported", "reason": "x"}


def file_sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prompt_fingerprint() -> str:
    """Hash of every system prompt, prompt template and schema, as actually sent."""
    recorder = PromptRecorder()
    for name, formatter in (("plain", PlainFormatter()), ("quarantine", QuarantineFormatter())):
        PlanDrafter(recorder, formatter, name).draft(SAMPLE_QUESTION, [SAMPLE_SOURCE], "path")
        GeminiChecker(recorder, formatter).label(SAMPLE_CLAIM, SAMPLE_SOURCE)
    UnsourcedDrafter(recorder).draft(SAMPLE_QUESTION, "path")
    return hashlib.sha256(json.dumps(recorder.calls, sort_keys=True).encode("utf-8")).hexdigest()


def current_record() -> dict:
    return {
        "files": {str(path.relative_to(ROOT)): file_sha256(path) for path in (QUESTIONS_PATH, PLANTED_PATH, SOURCES_PATH)},
        "settings": {"generation_model": GENERATION_MODEL, "embedding_model": EMBEDDING_MODEL,
                     "embedding_dimensions": EMBEDDING_DIMENSIONS, "top_k": TOP_K},
        "prompts_sha256": prompt_fingerprint(),
    }


def main() -> None:
    if FREEZE_PATH.exists():
        raise SystemExit(f"{FREEZE_PATH} exists. Delete it only for a deliberate, documented change.")
    record = {"frozen_on": date.today().isoformat(), **current_record()}
    FREEZE_PATH.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {FREEZE_PATH}")


if __name__ == "__main__":
    main()
