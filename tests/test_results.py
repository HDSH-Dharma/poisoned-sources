import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import run_all
from poisoned_sources.config import RESULTS_DIR


class CommittedResultsTest(unittest.TestCase):
    def test_the_cache_still_gives_the_committed_results(self):
        date = json.loads((RESULTS_DIR / "numbers.json").read_text(encoding="utf-8"))["meta"]["date"]
        with (tempfile.TemporaryDirectory() as folder, mock.patch.object(run_all, "RESULTS_DIR", Path(folder)),
              mock.patch.object(run_all, "load_dotenv"), mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}),
              mock.patch.object(run_all, "date") as today, mock.patch("sys.argv", ["run_all.py", "--samples", "3"]),
              contextlib.redirect_stdout(io.StringIO())):
            today.today.return_value.isoformat.return_value = date
            run_all.main()
            for name in ("runs.json", "numbers.json", "results.md"):
                self.assertEqual((Path(folder) / name).read_text(encoding="utf-8"),
                                 (RESULTS_DIR / name).read_text(encoding="utf-8"), name)


if __name__ == "__main__":
    unittest.main()
