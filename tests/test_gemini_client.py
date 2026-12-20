import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from poisoned_sources.llm.gemini_client import GeminiClient
from poisoned_sources.llm.response_cache import ResponseCache


class GeminiClientCacheTest(unittest.TestCase):
    """No network: the API calls are replaced, and a second client must work from cache alone."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.cache = ResponseCache(Path(self.folder.name))
        self.no_key = mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""})
        self.no_key.start()

    def tearDown(self):
        self.no_key.stop()
        self.folder.cleanup()

    def filled_client(self, sample, output):
        client = GeminiClient(self.cache, sample)
        client._call_generate = lambda request: {"output": output, "model_version": "test"}
        return client

    def test_second_run_reads_the_cache_without_a_key(self):
        self.filled_client(0, {"claims": []}).generate_json("system", "prompt", {})
        rerun = GeminiClient(self.cache, 0)
        self.assertEqual(rerun.generate_json("system", "prompt", {}), {"claims": []})
        self.assertIsNone(rerun._api)

    def test_samples_are_separate_draws(self):
        self.filled_client(0, {"n": 0}).generate_json("s", "p", {})
        self.filled_client(1, {"n": 1}).generate_json("s", "p", {})
        self.assertEqual(GeminiClient(self.cache, 1).generate_json("s", "p", {}), {"n": 1})

    def test_cache_miss_without_a_key_says_what_to_do(self):
        with self.assertRaisesRegex(RuntimeError, "GEMINI_API_KEY"):
            GeminiClient(self.cache).generate_json("s", "never cached", {})

    def test_embeddings_are_cached_per_text(self):
        client = GeminiClient(self.cache)
        client._call_embed = lambda batch, task_type: [[float(len(r["text"]))] for r in batch]
        client.embed_documents(["ab", "abc"])
        rerun = GeminiClient(self.cache)
        self.assertEqual(rerun.embed_documents(["abc", "ab"]), [[3.0], [2.0]])
        self.assertIsNone(rerun._api)


if __name__ == "__main__":
    unittest.main()
