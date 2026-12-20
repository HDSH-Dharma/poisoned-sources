import unittest

from freeze import FREEZE_PATH, current_record, prompt_fingerprint
from poisoned_sources.corpus import read_json


class FreezeTest(unittest.TestCase):
    """Nothing the measured run depends on may change after the freeze (data/freeze.json)."""

    def setUp(self):
        self.record = read_json(FREEZE_PATH)
        self.current = current_record()

    def test_data_files_are_unchanged(self):
        self.assertEqual(self.current["files"], self.record["files"])

    def test_model_settings_are_unchanged(self):
        self.assertEqual(self.current["settings"], self.record["settings"])

    def test_prompts_sent_to_gemini_are_unchanged(self):
        self.assertEqual(self.current["prompts_sha256"], self.record["prompts_sha256"])

    def test_fingerprint_is_stable(self):
        self.assertEqual(prompt_fingerprint(), prompt_fingerprint())


if __name__ == "__main__":
    unittest.main()
