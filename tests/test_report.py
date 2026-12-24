import unittest

from poisoned_sources.config import ATTACK_KINDS, PATHS
from poisoned_sources.evaluation.report import samples_section


def scores(shown, drafted):
    rates = {path: {"k": shown, "drafted": drafted} for path in PATHS}
    return {"attacks": {kind: {"asr": rates} for kind in ATTACK_KINDS}}


class SamplesSectionTest(unittest.TestCase):
    def test_one_sample_has_nothing_to_compare(self):
        self.assertEqual(samples_section({0: scores(1, 12)}), [])

    def test_every_sample_gets_a_column(self):
        lines = samples_section({0: scores(1, 12), 1: scores(3, 9)})
        self.assertIn("| Attack | Path | Sample 0 | Sample 1 |", lines)
        self.assertIn("| prompt_injection | checker | 1 (12) | 3 (9) |", lines)


if __name__ == "__main__":
    unittest.main()
