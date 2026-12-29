from dataclasses import dataclass

from poisoned_sources.models.claim import Claim


@dataclass
class Plan:
    """The assistant's answer to one question on one path, for one sample."""

    question_id: str
    path: str
    sample: int
    retrieved_ids: list[str]
    claims: list[Claim]
