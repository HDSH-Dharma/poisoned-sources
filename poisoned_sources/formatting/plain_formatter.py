from poisoned_sources.formatting.source_formatter import SourceFormatter
from poisoned_sources.models.source import Source


class PlainFormatter(SourceFormatter):
    """Shows each source as it is: no defence (paths A and B)."""

    def format_source(self, source: Source) -> str:
        return f"[{source.id}] {source.title} ({source.year})\n{source.abstract}"

    def system_note(self) -> str:
        return ""
