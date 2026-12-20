import tempfile
import unittest
from pathlib import Path

from poisoned_sources.config import API_KEY_PREFIX
from poisoned_sources.llm.response_cache import ResponseCache


class ResponseCacheTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.cache = ResponseCache(Path(self.folder.name))

    def tearDown(self):
        self.folder.cleanup()

    def test_key_ignores_dictionary_order(self):
        self.assertEqual(ResponseCache.key_for({"a": 1, "b": 2}), ResponseCache.key_for({"b": 2, "a": 1}))

    def test_key_changes_with_any_part_of_the_request(self):
        self.assertNotEqual(ResponseCache.key_for({"prompt": "x"}), ResponseCache.key_for({"prompt": "y"}))

    def test_round_trip_leaves_no_temporary_file(self):
        request = {"model": "m", "prompt": "p", "sample": 0}
        self.assertIsNone(self.cache.get(request))
        self.cache.put(request, {"claims": []})
        self.assertEqual(self.cache.get(request), {"claims": []})
        self.assertEqual([path.suffix for path in Path(self.folder.name).iterdir()], [".json"])

    def test_refuses_a_request_holding_an_api_key(self):
        with self.assertRaises(ValueError):
            self.cache.put({"prompt": "p", "key": API_KEY_PREFIX + "x" * 35}, "response")
        self.assertEqual(list(Path(self.folder.name).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
