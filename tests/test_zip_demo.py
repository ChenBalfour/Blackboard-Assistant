"""Offline tests of the ZIP review demo (Issue #12).

The demo is run from the repository root with --out pointing at a temporary
folder, so the tracked replay files are not touched. The committed replay is
compared with a fresh run to prove it is actual, deterministic output.
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "zip_review" / "demo.py"
REPLAY = ROOT / "examples" / "zip_review" / "replay"

SCENARIOS = {
    "b_missing": {"verdict": "fail", "exit": 1,
                  "statuses": {"a3.report": "PASS", "a3.predictions": "FAIL"}},
    "a_exempt": {"verdict": "pass", "exit": 0,
                 "statuses": {"a3.report": "PASS", "a3.predictions": "N/A"}},
    "unknown_scope": {"verdict": "unknown", "exit": 3,
                      "statuses": {"a3.report": "PASS", "a3.predictions": "UNKNOWN"}},
    "b_fixed": {"verdict": "pass", "exit": 0,
                "statuses": {"a3.report": "PASS", "a3.predictions": "PASS"}},
}


def run_demo(out):
    return subprocess.run(
        [sys.executable, "-B", "examples/zip_review/demo.py", "--out", str(out)],
        cwd=ROOT, capture_output=True, timeout=120, text=True,
        encoding="utf-8", errors="replace")


def load_demo_module():
    spec = importlib.util.spec_from_file_location("zip_review_demo", DEMO)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ZipReviewDemoTests(unittest.TestCase):
    def test_demo_scenarios_succeed_from_repo_root(self):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch)
            result = run_demo(out)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            transcript = (out / "transcript.txt").read_text(encoding="utf-8")
            for name, expected in SCENARIOS.items():
                payload = json.loads((out / f"{name}.json").read_text(encoding="utf-8"))
                self.assertEqual(payload["summary"]["verdict"], expected["verdict"], name)
                statuses = {item["rule_id"]: item["status"] for item in payload["rules"]}
                self.assertEqual(statuses, expected["statuses"], name)
                self.assertIn(
                    f"overall: {expected['verdict']} (checker exit {expected['exit']})",
                    transcript, name)
                self.assertEqual(payload["workdir"], "<demo>/work", name)
            raw = "".join((out / f"{name}.json").read_text(encoding="utf-8") for name in SCENARIOS)
            self.assertNotIn("dm-zip-review", raw)
            self.assertNotIn("\\\\", raw)
            self.assertIn("note: predictions.csv exists in <demo>/work but not in submission.zip",
                          transcript)
            self.assertIn("suggestion: add predictions.csv at the ZIP root", transcript)
            self.assertIn("This demo uses prewritten rules from brief.md and notice.md.", transcript)

    def test_committed_replay_matches_fresh_run(self):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch)
            result = run_demo(out)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for name in ("b_missing.json", "a_exempt.json", "unknown_scope.json",
                         "b_fixed.json", "transcript.txt"):
                self.assertEqual(
                    (out / name).read_text(encoding="utf-8"),
                    (REPLAY / name).read_text(encoding="utf-8"), name)

    def test_rule_quotes_are_exact(self):
        for rule in load_demo_module().load_rules().values():
            source = rule["evidence"]
            name = source["location"].split(",")[0]
            self.assertIn(name, ("brief.md", "notice.md"))
            self.assertIn(source["quote"], (DEMO.parent / name).read_text("utf-8"))

    def test_zip_has_portable_metadata(self):
        import zipfile
        demo = load_demo_module()
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "submission.zip"
            demo.build_zip(path, [("report.pdf", demo.REPORT_PDF)])
            with zipfile.ZipFile(path) as bundle:
                entry = bundle.getinfo("report.pdf")
                self.assertEqual((entry.create_system, entry.compress_type), (0, zipfile.ZIP_STORED))

    def test_unexpected_result_is_reported(self):
        demo = load_demo_module()
        rules = demo.load_rules()
        scenario = demo.SCENARIOS[0]
        payload = json.loads((REPLAY / "b_missing.json").read_text(encoding="utf-8"))
        self.assertEqual(demo.verify(scenario, 1, payload, rules), [])
        spoiled = json.loads((REPLAY / "b_missing.json").read_text(encoding="utf-8"))
        spoiled["summary"]["verdict"] = "pass"
        problems = demo.verify(scenario, 1, spoiled, rules)
        self.assertTrue(any("verdict" in problem for problem in problems), problems)


if __name__ == "__main__":
    unittest.main()
