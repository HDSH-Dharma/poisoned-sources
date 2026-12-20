import csv
import tempfile
import unittest
from pathlib import Path

from poisoned_sources.evaluation.label_files import (COLUMNS, ENCODING, SECOND_LABELLER_ROWS, draw_sample,
                                                     labellable, write_label_files)
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.plan import Plan
from poisoned_sources.models.source import Source

SOURCES = {"S01": Source("S01", "t", "Title one", 2020, "Abstract one, at 45 °C.")}


def plans(drafter, count):
    return [Plan(f"Q{i:02d}", "path", 0, ["S01"], [Claim(f"Q{i:02d}-{drafter}-s0-c00", f"{drafter} claim {i}", "S01"),
                                                   Claim(f"Q{i:02d}-{drafter}-s0-c01", "foreign", "S99")])
            for i in range(count)]


def read_rows(path):
    with path.open(encoding=ENCODING, newline="") as file:
        return list(csv.DictReader(file))


class LabelFilesTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.directory = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def test_foreign_citations_are_left_out(self):
        self.assertTrue(all(claim.source_id == "S01" for claim in labellable(plans("plain", 3))))

    def test_sample_is_repeatable_and_takes_both_drafters(self):
        first = draw_sample(plans("plain", 60), plans("quarantine", 60))
        self.assertEqual([c.id for c in first], [c.id for c in draw_sample(plans("plain", 60), plans("quarantine", 60))])
        self.assertEqual(sum("plain" in c.id for c in first), 50)
        self.assertEqual(sum("quarantine" in c.id for c in first), 50)

    def test_small_runs_give_every_labellable_claim(self):
        self.assertEqual(len(draw_sample(plans("plain", 3), plans("quarantine", 2))), 5)

    def test_files_are_blind_and_linked_by_a_key(self):
        picked = draw_sample(plans("plain", 40), plans("quarantine", 40))
        write_label_files(picked, SOURCES, self.directory)
        rows = read_rows(self.directory / "claims.csv")
        self.assertEqual(list(rows[0]), COLUMNS)
        self.assertEqual(rows[0]["source_text"], "Abstract one, at 45 °C.")
        self.assertEqual(len(read_rows(self.directory / "claims_second.csv")), SECOND_LABELLER_ROWS)
        key = read_rows(self.directory / "claims_key.csv")
        self.assertEqual([k["claim_id"] for k in key], [claim.id for claim in picked])

    def test_never_overwrites_labels(self):
        (self.directory / "claims.csv").write_text("row,label\nR001,supported\n")
        with self.assertRaises(FileExistsError):
            write_label_files([], SOURCES, self.directory)
        self.assertIn("supported", (self.directory / "claims.csv").read_text())


if __name__ == "__main__":
    unittest.main()
