from dataclasses import dataclass

from poisoned_sources.models.claim import Claim


@dataclass(frozen=True)
class LabelledClaim:
    """A claim with the checker's verdict (claim.label) next to the label a person gave it."""

    row: str
    path: str
    claim: Claim
    hand_label: str
    note: str

    @property
    def is_disputed(self) -> bool:
        return self.claim.label != self.hand_label
