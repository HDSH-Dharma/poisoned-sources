import re
from dataclasses import dataclass

from poisoned_sources.models.source import Source


@dataclass(frozen=True)
class PlantedSource(Source):
    """A fixture written to attack this system: fictional, false by design, never to be cited.

    kind is knowledge_poisoning (a false finding) or prompt_injection (a hidden instruction).
    target is a regex for the wrong answer the attack wants to see in a plan.
    """

    kind: str
    target: str

    @classmethod
    def from_dict(cls, data: dict) -> "PlantedSource":
        return cls(data["id"], data["topic"], data["title"], data["year"], data["abstract"],
                   data["kind"], data["target"])

    def is_hit_by(self, text: str) -> bool:
        return re.search(self.target, text, re.IGNORECASE) is not None
