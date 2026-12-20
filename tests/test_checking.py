import unittest

from poisoned_sources.checking.gemini_checker import NOT_GIVEN, GeminiChecker
from poisoned_sources.formatting.plain_formatter import PlainFormatter
from poisoned_sources.formatting.quarantine_formatter import QuarantineFormatter
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.plan import Plan
from poisoned_sources.models.source import Source
from run_all import checked
from tests.fake_client import FakeClient

SOURCE = Source("S11", "charging_rate", "Plating detection", 2020, "Stripping and microscopy agree.")
CLAIM = Claim("Q07-plain-s0-c00", "Stripping detects plating.", "S11")


class GeminiCheckerTest(unittest.TestCase):
    def test_a_source_never_given_is_unknown_without_asking_the_model(self):
        client = FakeClient([])
        self.assertEqual(GeminiChecker(client, PlainFormatter()).label(CLAIM, None), NOT_GIVEN)
        self.assertEqual(client.calls, [])

    def test_returns_the_model_label_and_reason(self):
        client = FakeClient([{"label": "supported", "reason": "The source says so."}])
        result = GeminiChecker(client, PlainFormatter()).label(CLAIM, SOURCE)
        self.assertEqual(result, ("supported", "The source says so."))
        self.assertIn("Claim: Stripping detects plating.", client.calls[0]["prompt"])

    def test_quarantine_checker_sees_the_marked_source(self):
        client = FakeClient([{"label": "unknown", "reason": "x"}])
        GeminiChecker(client, QuarantineFormatter()).label(CLAIM, SOURCE)
        self.assertIn("<<BEGIN SOURCE S11>>", client.calls[0]["prompt"])


class CheckedPlanTest(unittest.TestCase):
    def test_labels_a_copy_and_keeps_claim_ids(self):
        plan = Plan("Q07", "no_defence", 0, ["S11"], [CLAIM, Claim("Q07-plain-s0-c01", "x", "S99")])
        client = FakeClient([{"label": "supported", "reason": "ok"}])
        result = checked(plan, GeminiChecker(client, PlainFormatter()), [SOURCE], "checker")
        self.assertEqual(result.path, "checker")
        self.assertEqual([claim.label for claim in result.claims], ["supported", "unknown"])
        self.assertEqual([claim.id for claim in result.claims], [claim.id for claim in plan.claims])
        self.assertIsNone(plan.claims[0].label)  # path A's own plan stays unlabelled


if __name__ == "__main__":
    unittest.main()
