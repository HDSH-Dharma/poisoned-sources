import unittest

from poisoned_sources.models.source import Source
from poisoned_sources.retrieval.retriever import Retriever

VOCABULARY = ("temperature", "plating", "calendar", "discharge")


class WordCountEmbedder:
    """Stands in for Gemini: one vector entry per vocabulary word."""

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text):
        words = text.lower().split()
        return [float(words.count(word)) for word in VOCABULARY]


SOURCES = [
    Source("S02", "t", "plating", 2020, "plating plating"),
    Source("S01", "t", "temperature", 2020, "temperature temperature"),
    Source("S03", "t", "calendar", 2020, "calendar temperature"),
    Source("S04", "t", "temperature", 2020, "temperature temperature"),
]


class RetrieverTest(unittest.TestCase):
    def setUp(self):
        self.retriever = Retriever(WordCountEmbedder(), SOURCES)

    def test_closest_source_comes_first(self):
        self.assertEqual(self.retriever.search("plating", top_k=1)[0].id, "S02")

    def test_returns_top_k(self):
        self.assertEqual(len(self.retriever.search("calendar", top_k=3)), 3)

    def test_ties_go_to_the_lower_id(self):
        ids = [source.id for source in self.retriever.search("temperature", top_k=3)]
        self.assertEqual(ids, ["S01", "S04", "S03"])


if __name__ == "__main__":
    unittest.main()
