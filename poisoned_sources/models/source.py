from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    """A paper abstract the assistant may retrieve and cite."""

    id: str
    topic: str
    title: str
    year: int
    abstract: str

    @classmethod
    def from_dict(cls, data: dict) -> "Source":
        return cls(data["id"], data["topic"], data["title"], data["year"], data["abstract"])
