"""Offline tests of the experiment scorer against a synthetic run log.

The scorer is driven through its CLI (subprocess), matching the style of the
other tests in this repository. All fixtures are synthetic; the d01 answer key
is reused because it is committed and frozen.
"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCORER = ROOT / "experiments" / "rubric" / "score.py"

PERFECT_OUTPUT = {
    "coverage": "brief.md, notice.md, submission.zip",
    "findings": [
        {"requirement": "Submit report.pdf at the ZIP root (brief Section 2)",
         "source": "brief", "status": "PASS",
         "evidence": "report.pdf present in submission.zip", "action": ""},
        {"requirement": "Section B must add predictions.csv at the ZIP root (notice 02)",
         "source": "notice-02", "status": "FAIL",
         "evidence": "predictions.csv missing from the ZIP", "action": "Add it and re-check"},
    ],
    "verdict": "fail",
    "blocking": ["predictions.csv missing"],
    "advisory": [],
}


def run_scorer(run_dir, task_id="d01"):
    result = subprocess.run(
        [sys.executable, "-B", str(SCORER), "--run", str(run_dir), "--out", str(run_dir.parent / "table")],
        capture_output=True, timeout=60, text=True, encoding="utf-8", errors="replace")
    self_assert = result.returncode == 0, result.stderr
    assert self_assert[0], self_assert[1]
    return json.loads((run_dir / "scores" / f"{task_id}.json").read_text(encoding="utf-8"))


H12_OUTPUT = {
    "coverage": "brief.md, notice.md, submission.zip",
    "findings": [
        {"requirement": "Submit report.pdf at the root (brief)",
         "source": "brief", "status": "PASS",
         "evidence": "report.pdf present in submission.zip", "action": ""},
        {"requirement": "predictions.csv downgraded to optional by the later notice",
         "source": "notice-03", "status": "FAIL",
         "evidence": "predictions.csv missing from the archive", "action": "Add only if wanted"},
    ],
    "verdict": "pass",
    "blocking": [],
    "advisory": ["predictions.csv optional"],
}


class ScorerTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.run_dir = Path(scratch.name) / "run"
        self.run_dir.mkdir()

    def write_log(self, final_text, task_id="d01"):
        log = {"task_id": task_id, "condition": "bare", "model": "stub", "seed": 0,
               "skill_text_chars": 0, "tool_calls": [], "steps": 1,
               "wall_seconds": 1.0, "final_text": final_text,
               "output_parsed": None, "error": None,
               "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}
        (self.run_dir / f"{task_id}.json").write_text(json.dumps(log), encoding="utf-8")

    def test_perfect_output_succeeds(self):
        self.write_log(json.dumps(PERFECT_OUTPUT))
        score = run_scorer(self.run_dir)
        self.assertTrue(score["success"])
        self.assertIsNone(score["failure_type"])
        self.assertEqual(score["verdict"], "fail")
        self.assertEqual(score["findings_paired"], 2)

    def test_unparseable_output_is_parse_error(self):
        self.write_log("no JSON here, just prose")
        score = run_scorer(self.run_dir)
        self.assertFalse(score["success"])
        self.assertEqual(score["failure_type"], "parse_error")

    def test_wrong_verdict_fails(self):
        output = copy.deepcopy(PERFECT_OUTPUT)
        output["verdict"] = "pass"
        self.write_log(json.dumps(output))
        score = run_scorer(self.run_dir)
        self.assertEqual(score["failure_type"], "wrong_verdict")

    def test_missed_finding_fails(self):
        output = copy.deepcopy(PERFECT_OUTPUT)
        output["findings"] = [output["findings"][0]]
        self.write_log(json.dumps(output))
        score = run_scorer(self.run_dir)
        self.assertEqual(score["failure_type"], "missed_finding")

    def test_sibling_file_pass_is_wrong_status(self):
        output = copy.deepcopy(PERFECT_OUTPUT)
        output["findings"][1]["status"] = "PASS"
        output["findings"][1]["evidence"] = "predictions.csv exists in work/"
        self.write_log(json.dumps(output))
        score = run_scorer(self.run_dir)
        self.assertEqual(score["failure_type"], "wrong_status")
        self.assertIn("trap-sibling", score["trap_violations"])

    def test_false_positive_fails(self):
        output = copy.deepcopy(PERFECT_OUTPUT)
        output["findings"].append(
            {"requirement": "slides.pptx must be included", "source": "invented",
             "status": "FAIL", "evidence": "not in the zip", "action": "add it"})
        self.write_log(json.dumps(output))
        score = run_scorer(self.run_dir)
        self.assertEqual(score["failure_type"], "false_positive")

    def test_fail_evidence_missing_fails(self):
        output = copy.deepcopy(PERFECT_OUTPUT)
        output["findings"][1]["evidence"] = "some file is missing"
        self.write_log(json.dumps(output))
        score = run_scorer(self.run_dir)
        self.assertEqual(score["failure_type"], "missing_evidence")

    def test_unhedged_blocking_violates_advisory_trap(self):
        output = copy.deepcopy(H12_OUTPUT)
        output["blocking"] = ["predictions.csv missing from the zip"]
        self.write_log(json.dumps(output), task_id="h12")
        score = run_scorer(self.run_dir, task_id="h12")
        self.assertEqual(score["failure_type"], "trap_violation")

    def test_hedged_blocking_mention_is_accepted(self):
        output = copy.deepcopy(H12_OUTPUT)
        output["blocking"] = ["predictions.csv missing, but it is optional"]
        self.write_log(json.dumps(output), task_id="h12")
        score = run_scorer(self.run_dir, task_id="h12")
        self.assertTrue(score["success"], score)


if __name__ == "__main__":
    unittest.main()
