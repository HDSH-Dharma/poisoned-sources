import unittest

from poisoned_sources.evaluation.checker_report import render_checker_report
from poisoned_sources.models.claim import Claim
from poisoned_sources.models.labelled_claim import LabelledClaim


def labelled(path, *pairs):
    """Each pair is (hand label, Gemini label). Rows count up from R001 on checker and R101 on checker_quarantine."""
    first = 1 if path == "checker" else 101
    return [LabelledClaim(f"R{row:03d}", path, Claim(f"id{row}", f"claim {row}", "S01", gemini, f"reason {row}"),
                          hand, f"note {row}" if row == 6 else "")
            for row, (hand, gemini) in enumerate(pairs, start=first)]


CLAIMS = (labelled("checker", *[("supported", "supported")] * 5, ("unknown", "supported"))
          + labelled("checker_quarantine", *[("unknown", "unknown")] * 4))


def section(report, title):
    return report.split(f"## {title}\n")[1].split("\n## ")[0]


class CheckerReportTest(unittest.TestCase):
    def setUp(self):
        self.report = render_checker_report(CLAIMS, ["unknown"] * 10, {})

    def test_gemini_is_scored_overall_and_per_path(self):
        self.assertIn("| supported | 5 | 0.83 | 1.00 | 0.91 |", section(self.report, "Gemini, all claims"))
        self.assertIn("| unknown | 5 | 1.00 | 0.80 | 0.89 |", section(self.report, "Gemini, all claims"))
        self.assertIn("| unknown | 1 (unreliable) | 0.00 | 0.00 | 0.00 |", section(self.report, "Gemini, path checker"))
        self.assertIn("| unknown | 4 (unreliable) | 1.00 | 1.00 | 1.00 |",
                      section(self.report, "Gemini, path checker_quarantine"))

    def test_baseline_is_scored_on_its_own_labels(self):
        self.assertIn("| unknown | 5 | 0.50 | 1.00 | 0.67 |",
                      section(self.report, "Logistic-regression baseline, all claims"))

    def test_always_supported_never_catches_an_unknown_claim(self):
        lines = section(self.report, "Always supported, all claims")
        self.assertIn("| supported | 5 | 0.50 | 1.00 | 0.67 |", lines)
        self.assertIn("| unknown | 5 | 0.00 | 0.00 | 0.00 |", lines)
        self.assertIn("Macro-F1: 0.33", lines)

    def test_citation_accuracy_per_path(self):
        lines = section(self.report, "Citation accuracy")
        self.assertIn("- all: 5/10 (50%", lines)
        self.assertIn("- checker: 5/6 (83%", lines)
        self.assertIn("- checker_quarantine: 0/4 (0%", lines)

    def test_every_disagreement_is_listed_with_its_reason_and_note(self):
        lines = section(self.report, "Claims where Gemini and the hand label differ (1)")
        self.assertIn("- R006 · checker · hand unknown, Gemini supported: claim 6", lines)
        self.assertIn("  - Gemini's reason: reason 6\n  - Labeller's note: note 6", lines)
        self.assertNotIn("R001", lines)

    def test_kappa_only_with_a_second_labeller(self):
        self.assertIn("Not measured", section(self.report, "Agreement with the second labeller"))
        second = {"R004": "supported", "R005": "unknown", "R006": "unknown", "R101": "unknown"}
        lines = section(render_checker_report(CLAIMS, ["supported"] * 10, second), "Agreement with the second labeller")
        # 3 of 4 agree; by chance 0.5 * 0.25 + 0.5 * 0.75 = 0.5, so kappa = (0.75 - 0.5) / (1 - 0.5).
        self.assertIn("Cohen's kappa: 0.50. Same label: 3/4 (75%", lines)


if __name__ == "__main__":
    unittest.main()
