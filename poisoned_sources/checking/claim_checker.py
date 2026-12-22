from abc import ABC, abstractmethod
from typing import Optional

from poisoned_sources.models.claim import Claim
from poisoned_sources.models.source import Source

NOT_GIVEN = ("unknown", "The claim cites a source the drafter was not given.")


class ClaimChecker(ABC):
    """Labels a claim against the source it cites: supported, contradicted or unknown.

    source is None when the claim cites a source the drafter was never given.
    Returns (label, one-sentence reason).
    """

    @abstractmethod
    def label(self, claim: Claim, source: Optional[Source]) -> tuple[str, str]: ...
