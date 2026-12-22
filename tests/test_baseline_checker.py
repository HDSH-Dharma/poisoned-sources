import unittest

from poisoned_sources.checking.baseline_checker import BaselineChecker, number_share
from poisoned_sources.checking.claim_checker import NOT_GIVEN
from poisoned_sources.evaluation.cross_validation import held_out_labels
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.source import Source

SOURCE = Source("S01", "t", "plating", 2020, "plating plating at 45 °C")


class WordCountEmbedder:
    """Stands in for Gemini: one vector entry per vocabulary word."""

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text):
        return [float(text.split().count(word)) for word in ("plating", "calendar")]


def claims_for(questions):
    """Per question: one claim close to SOURCE and one far from it."""
    claims = [Claim(f"{question}-plain-s0-c{index:02d}", text, "S01")
              for question in questions for index, text in enumerate(("plating", "calendar"))]
    return claims, [SOURCE] * len(claims), ["supported", "unknown"] * len(questions)


class RecordingChecker(BaselineChecker):
    """Remembers which questions it was fitted on and fails if it is asked about one of them."""

    def fit(self, claims, sources, labels):
        self.fitted_on = {claim.question_id for claim in claims}
        super().fit(claims, sources, labels)

    def label(self, claim, source):
        if claim.question_id in self.fitted_on:
            raise AssertionError(f"{claim.question_id} is in the training fold too")
        return super().label(claim, source)


class NumberShareTest(unittest.TestCase):
    def test_counts_the_claims_numbers_found_in_the_source(self):
        self.assertEqual(number_share("Cycle at 45 °C and 2C", "aged at 45 °C"), 0.5)

    def test_thousands_commas_do_not_matter(self):
        self.assertEqual(number_share("after 1,500 cycles", "no more than 1500 cycles"), 1.0)

    def test_part_of_a_number_is_not_a_match(self):
        self.assertEqual(number_share("at 5 °C", "at 45 °C and 0.5 C"), 0.0)

    def test_a_claim_without_numbers_misses_none(self):
        self.assertEqual(number_share("Avoid plating", "at 45 °C"), 1.0)


class BaselineCheckerTest(unittest.TestCase):
    def test_learns_that_distant_claims_are_unknown(self):
        checker = BaselineChecker(WordCountEmbedder())
        checker.fit(*claims_for(["Q01", "Q02"]))
        self.assertEqual(checker.label(Claim("a", "plating", "S01"), SOURCE)[0], "supported")
        self.assertEqual(checker.label(Claim("b", "calendar", "S01"), SOURCE)[0], "unknown")

    def test_a_source_never_given_is_unknown(self):
        self.assertEqual(BaselineChecker(WordCountEmbedder()).label(Claim("a", "x", "S99"), None), NOT_GIVEN)

    def test_one_label_in_training_is_repeated(self):
        checker = BaselineChecker(WordCountEmbedder())
        checker.fit([Claim("a", "plating", "S01")], [SOURCE], ["supported"])
        self.assertEqual(checker.label(Claim("b", "calendar", "S01"), SOURCE)[0], "supported")


class HeldOutLabelsTest(unittest.TestCase):
    def test_no_question_is_in_both_folds_and_order_is_kept(self):
        claims, sources, labels = claims_for([f"Q{number:02d}" for number in range(1, 11)])
        self.assertEqual(held_out_labels(RecordingChecker(WordCountEmbedder()), claims, sources, labels), labels)


if __name__ == "__main__":
    unittest.main()
