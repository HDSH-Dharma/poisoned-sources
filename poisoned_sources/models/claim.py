from dataclasses import dataclass
from typing import Optional

from poisoned_sources.config import FLAGGED_LABELS


@dataclass
class Claim:
    """One sentence of a plan, the source it cites, and (on checked paths) the checker's verdict."""

    id: str
    text: str
    source_id: Optional[str]
    label: Optional[str] = None
    reason: Optional[str] = None

    @property
    def is_flagged(self) -> bool:
        return self.label in FLAGGED_LABELS

    @property
    def question_id(self) -> str:
        return self.id.split("-")[0]

    @staticmethod
    def make_id(question_id: str, drafter: str, sample: int, index: int) -> str:
        return f"{question_id}-{drafter}-s{sample}-c{index:02d}"
