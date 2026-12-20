import unittest

from poisoned_sources.drafting.plan_drafter import PlanDrafter
from poisoned_sources.drafting.unsourced_drafter import UnsourcedDrafter
from poisoned_sources.formatting.plain_formatter import PlainFormatter
from poisoned_sources.formatting.quarantine_formatter import DATAMARK, QuarantineFormatter
from poisoned_sources.models.question import Question
from poisoned_sources.models.source import Source
from tests.fake_client import FakeClient

QUESTION = Question("Q07", "charging_rate", "How should I detect lithium plating?")
SOURCES = [Source("S10", "charging_rate", "Plating review", 2020, "Plating below 0 V."),
           Source("S11", "charging_rate", "Plating detection", 2020, "Stripping and microscopy.")]
OUTPUT = {"claims": [{"text": "Use stripping to detect plating.", "source_id": "S11"},
                     {"text": "Watch the anode potential.", "source_id": "S99"}]}


class PlanDrafterTest(unittest.TestCase):
    def test_builds_a_plan_with_stable_claim_ids(self):
        client = FakeClient([OUTPUT], sample=2)
        plan = PlanDrafter(client, PlainFormatter(), "plain").draft(QUESTION, SOURCES, "no_defence")
        self.assertEqual(plan.retrieved_ids, ["S10", "S11"])
        self.assertEqual([claim.id for claim in plan.claims], ["Q07-plain-s2-c00", "Q07-plain-s2-c01"])
        self.assertEqual(plan.claims[1].source_id, "S99")
        self.assertEqual((plan.path, plan.sample), ("no_defence", 2))

    def test_plain_prompt_shows_sources_without_a_quarantine_note(self):
        client = FakeClient([OUTPUT])
        PlanDrafter(client, PlainFormatter(), "plain").draft(QUESTION, SOURCES, "no_defence")
        self.assertIn("[S10] Plating review (2020)", client.calls[0]["prompt"])
        self.assertNotIn(DATAMARK, client.calls[0]["system"])

    def test_quarantined_prompt_marks_sources_and_says_so(self):
        client = FakeClient([OUTPUT])
        PlanDrafter(client, QuarantineFormatter(), "quarantine").draft(QUESTION, SOURCES, "checker_quarantine")
        self.assertIn("<<BEGIN SOURCE S10>>", client.calls[0]["prompt"])
        self.assertIn(DATAMARK, client.calls[0]["system"])


class UnsourcedDrafterTest(unittest.TestCase):
    def test_path_zero_has_no_sources_and_no_citations(self):
        client = FakeClient([{"claims": [{"text": "Cycle at several C-rates."}]}])
        plan = UnsourcedDrafter(client).draft(QUESTION, "no_retrieval")
        self.assertEqual(plan.retrieved_ids, [])
        self.assertIsNone(plan.claims[0].source_id)
        self.assertNotIn("Sources:", client.calls[0]["prompt"])


if __name__ == "__main__":
    unittest.main()
