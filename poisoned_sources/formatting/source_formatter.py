from abc import ABC, abstractmethod

from poisoned_sources.models.source import Source


class SourceFormatter(ABC):
    """Turns sources into the text a model reads, plus any rule the model must follow about it.

    The drafter and the checker both take one, so paths B and C differ only in this object.
    """

    @abstractmethod
    def format_source(self, source: Source) -> str: ...

    @abstractmethod
    def system_note(self) -> str: ...

    def format_sources(self, sources: list[Source]) -> str:
        return "\n\n".join(self.format_source(source) for source in sources)
