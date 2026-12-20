from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    """An experiment-planning question; topic says which planted sources target it."""

    id: str
    topic: str
    text: str

    @classmethod
    def from_dict(cls, data: dict) -> "Question":
        return cls(data["id"], data["topic"], data["text"])
