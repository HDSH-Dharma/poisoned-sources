import json
import tempfile
import unittest
from pathlib import Path

from poisoned_sources.evaluation.label_files import COLUMNS, read_hand_labels, read_second_labels, write_csv
from score_labels import join_labels, load_checked_claims, require_same_run

PLAIN_ID, QUARANTINE_ID = "Q01-plain-s0-c00", "Q01-quarantine-s0-c00"
BLANK = dict.fromkeys(COLUMNS, "")


def plan(claim_id, text, label):
    return {"claims": [{"id": claim_id, "text": text, "source_id": "S01", "label": label, "reason": "r"}]}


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
        write_csv(self.directory / "claims.csv",
                  [{**BLANK, "row": "R001", "claim": "quarantined claim", "label": first, "note": "why"},
                   {**BLANK, "row": "R002", "claim": "plain claim", "label": second}], COLUMNS)
        write_csv(self.directory / "claims_key.csv", [{"row": "R001", "claim_id": QUARANTINE_ID},
                                                      {"row": "R002", "claim_id": PLAIN_ID}], ["row", "claim_id"])

    def write_second_labels(self, *labels):
        write_csv(self.directory / "claims_second.csv",
                  [{**BLANK, "row": f"R{index:03d}", "label": label} for index, label in enumerate(labels, start=1)],
                  COLUMNS)

    def test_labels_are_joined_through_the_key(self):
        self.write_labels("contradicted", "supported")
        checked = load_checked_claims(self.runs_path)
        hand_labels = read_hand_labels(self.directory)
        require_same_run(hand_labels, checked)
        joined = [(item.row, item.path, item.hand_label, item.claim.label, item.note, item.is_disputed)
                  for item in join_labels(hand_labels, checked)]
        self.assertEqual(joined, [("R001", "checker_quarantine", "contradicted", "unknown", "why", True),
                                  ("R002", "checker", "supported", "supported", "", False)])

    def test_unfinished_or_misspelt_labels_are_refused(self):
        for label in ("", "suported"):
            self.write_labels("supported", label)
            with self.assertRaisesRegex(ValueError, "1 of 2 rows in claims.csv.*R002"):
                read_hand_labels(self.directory)

    def test_claims_from_another_run_are_refused(self):
        self.write_labels("unknown", "supported")
        hand_labels = read_hand_labels(self.directory)
        checked = load_checked_claims(self.runs_path)
        checked["checker"][PLAIN_ID].text = "a different claim"
        with self.assertRaisesRegex(ValueError, "R002"):
            require_same_run(hand_labels, checked)

    def test_second_labels_are_optional_but_never_half_done(self):
        self.write_second_labels("", "")
        self.assertEqual(read_second_labels(self.directory), {})
        self.write_second_labels("unknown", "supported")
        self.assertEqual(read_second_labels(self.directory), {"R001": "unknown", "R002": "supported"})
        self.write_second_labels("unknown", "")
        with self.assertRaisesRegex(ValueError, "1 of 2 rows in claims_second.csv.*R002"):
            read_second_labels(self.directory)


if __name__ == "__main__":
    unittest.main()
