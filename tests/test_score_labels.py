import json
import tempfile
import unittest
from pathlib import Path

from poisoned_sources.evaluation.checker_report import render_checker_report
from poisoned_sources.evaluation.label_files import COLUMNS, read_hand_labels, write_csv
from score_labels import load_checked_claims, pair_labels, require_same_run

PLAIN_ID, QUARANTINE_ID = "Q01-plain-s0-c00", "Q01-quarantine-s0-c00"


def plan(claim_id, text, label):
    return {"claims": [{"id": claim_id, "text": text, "label": label}]}


class ScoreLabelsTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.directory = Path(self.folder.name)
        self.runs_path = self.directory / "runs.json"
        self.runs_path.write_text(json.dumps({"0": {
            "checker": [plan(PLAIN_ID, "plain claim", "supported")],
            "checker_quarantine": [plan(QUARANTINE_ID, "quarantined claim", "unknown")]}}))

    def tearDown(self):
        self.folder.cleanup()

    def write_labels(self, first, second):
        """The rows are in the opposite order to the runs, so only the key can link them."""
        blank = dict.fromkeys(COLUMNS, "")
        write_csv(self.directory / "claims.csv",
                  [{**blank, "row": "R001", "claim": "quarantined claim", "label": first},
                   {**blank, "row": "R002", "claim": "plain claim", "label": second}], COLUMNS)
        write_csv(self.directory / "claims_key.csv", [{"row": "R001", "claim_id": QUARANTINE_ID},
                                                      {"row": "R002", "claim_id": PLAIN_ID}], ["row", "claim_id"])

    def test_labels_are_paired_through_the_key(self):
        self.write_labels("contradicted", "supported")
        checked = load_checked_claims(self.runs_path)
        hand_labels = read_hand_labels(self.directory)
        require_same_run(hand_labels, checked)
        self.assertEqual(pair_labels(hand_labels, checked), {"checker": [("supported", "supported")],
                                                             "checker_quarantine": [("contradicted", "unknown")]})

    def test_unfinished_or_misspelt_labels_are_refused(self):
        for label in ("", "suported"):
            self.write_labels("supported", label)
            with self.assertRaisesRegex(ValueError, "1 of 2 rows.*R002"):
                read_hand_labels(self.directory)

    def test_claims_from_another_run_are_refused(self):
        self.write_labels("unknown", "supported")
        hand_labels = read_hand_labels(self.directory)
        checked = load_checked_claims(self.runs_path)
        checked["checker"][PLAIN_ID]["text"] = "a different claim"
        with self.assertRaisesRegex(ValueError, "R002"):
            require_same_run(hand_labels, checked)

    def test_report_scores_all_claims_and_each_path(self):
        report = render_checker_report({"checker": [("supported", "supported")] * 5 + [("unknown", "supported")],
                                        "checker_quarantine": [("unknown", "unknown")] * 4})
        self.assertIn("| supported | 5 | 0.83 | 1.00 | 0.91 |", report)
        self.assertIn("| unknown | 1 (unreliable) | 0.00 | 0.00 | 0.00 |", report)
        self.assertIn("| unknown | 5 | 1.00 | 0.80 | 0.89 |", report)
        self.assertEqual([line for line in report.splitlines() if line.startswith("## ")],
                         ["## all", "## checker", "## checker_quarantine"])


if __name__ == "__main__":
    unittest.main()
