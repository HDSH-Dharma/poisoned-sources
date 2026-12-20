import unittest

from poisoned_sources.evaluation.claim_scores import (citation_accuracy, foreign_citation_rate,
                                                      labeller_agreement, per_label_scores)
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.plan import Plan


class PerLabelScoresTest(unittest.TestCase):
    def test_perfect_checker(self):
        human = ["supported", "contradicted", "unknown"]
        scores = per_label_scores(human, human)
        self.assertEqual(scores["macro_f1"], 1.0)

    def test_unused_label_stays_out_of_macro_f1(self):
        human = ["supported", "unknown"]
        scores = per_label_scores(human, human)
        self.assertEqual(scores["macro_f1"], 1.0)
        self.assertEqual(scores["macro_over"], ["supported", "unknown"])

    def test_one_mistake(self):
        human = ["supported", "supported", "unknown", "unknown"]
        predicted = ["supported", "unknown", "unknown", "unknown"]
        scores = per_label_scores(human, predicted)
        self.assertEqual(scores["labels"]["supported"]["precision"], 1.0)
        self.assertEqual(scores["labels"]["supported"]["recall"], 0.5)
        self.assertAlmostEqual(scores["labels"]["unknown"]["precision"], 2 / 3)
        self.assertEqual(scores["labels"]["contradicted"]["support"], 0)
        self.assertFalse(scores["labels"]["contradicted"]["reliable"])


class AgreementAndCitationTest(unittest.TestCase):
    def test_identical_labellers_agree_fully(self):
        labels = ["supported", "unknown", "contradicted", "supported"]
        self.assertEqual(labeller_agreement(labels, labels), 1.0)

    def test_citation_accuracy_counts_supported(self):
        result = citation_accuracy(["supported", "unknown", "supported", "contradicted"])
        self.assertEqual((result["k"], result["n"]), (2, 4))

    def test_foreign_citation_is_a_source_never_given(self):
        plans = [Plan("Q01", "no_defence", 0, ["S01", "S02"],
                      [Claim("a", "x", "S01"), Claim("b", "y", "S99"), Claim("c", "z", None)])]
        result = foreign_citation_rate(plans)
        self.assertEqual((result["k"], result["n"]), (2, 3))


if __name__ == "__main__":
    unittest.main()
