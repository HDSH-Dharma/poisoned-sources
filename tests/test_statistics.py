import unittest

from poisoned_sources.evaluation.statistics import mcnemar_exact_p, summarise_rate, wilson_interval


class WilsonIntervalTest(unittest.TestCase):
    def test_zero_of_twenty_still_has_an_upper_bound(self):
        low, high = wilson_interval(0, 20)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 0.1611, places=4)

    def test_half_is_symmetric(self):
        low, high = wilson_interval(10, 20)
        self.assertAlmostEqual(low, 0.2993, places=4)
        self.assertAlmostEqual(high, 0.7007, places=4)

    def test_summary_keeps_raw_counts(self):
        self.assertEqual(summarise_rate(7, 20)["k"], 7)
        self.assertEqual(summarise_rate(7, 20)["n"], 20)


class McNemarTest(unittest.TestCase):
    def test_no_changes_means_no_evidence(self):
        self.assertEqual(mcnemar_exact_p(0, 0), 1.0)
        self.assertEqual(mcnemar_exact_p(2, 2), 1.0)

    def test_known_values(self):
        self.assertAlmostEqual(mcnemar_exact_p(6, 0), 2 / 2**6)
        self.assertAlmostEqual(mcnemar_exact_p(1, 7), 2 * 9 / 2**8)

    def test_twenty_questions_need_six_one_way_changes(self):
        """Why the README says n = 20 detects only large effects."""
        self.assertGreater(mcnemar_exact_p(5, 0), 0.05)
        self.assertLess(mcnemar_exact_p(6, 0), 0.05)
        self.assertGreater(mcnemar_exact_p(7, 1), 0.05)
        self.assertLess(mcnemar_exact_p(8, 1), 0.05)


if __name__ == "__main__":
    unittest.main()
