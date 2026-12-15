"""Offline test of the condition-blind judge's stub path."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCORER = ROOT / "experiments" / "rubric" / "score.py"
JUDGE = ROOT / "experiments" / "rubric" / "judge.py"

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


class JudgeTests(unittest.TestCase):
    def test_stub_judge_agrees_with_programmatic_scorer(self):
        with tempfile.TemporaryDirectory() as scratch:
            run_dir = Path(scratch) / "run"
            run_dir.mkdir()
            log = {"task_id": "d01", "condition": "bare", "model": "stub",
                   "seed": 0, "skill_text_chars": 0, "tool_calls": [],
                   "steps": 1, "wall_seconds": 1.0,
                   "final_text": json.dumps(PERFECT_OUTPUT),
                   "output_parsed": None, "error": None,
                   "usage": {"prompt_tokens": 10, "completion_tokens": 5,
                             "total_tokens": 15}}
            (run_dir / "d01.json").write_text(json.dumps(log), encoding="utf-8")
            scored = subprocess.run([sys.executable, "-B", str(SCORER),
                                     "--run", str(run_dir), "--out", str(run_dir.parent / "table")],
                                    capture_output=True, timeout=60, text=True,
                                    encoding="utf-8", errors="replace")
            self.assertEqual(scored.returncode, 0, scored.stderr)
            judged = subprocess.run([sys.executable, "-B", str(JUDGE),
                                     "--run", str(run_dir), "--sample", "1",
                                     "--stub"],
                                    capture_output=True, timeout=60, text=True,
                                    encoding="utf-8", errors="replace")
            self.assertEqual(judged.returncode, 0, judged.stderr)
            payload = json.loads((run_dir / "judge" / "judge.json")
                                 .read_text(encoding="utf-8"))
            self.assertEqual(payload["agreement_rate"], 1.0)
            self.assertTrue(payload["rows"][0]["agreement"])
            self.assertTrue(payload["rows"][0]["judge_pass"])


if __name__ == "__main__":
    unittest.main()
