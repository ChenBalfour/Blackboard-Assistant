"""Offline test of the published masked-review recomputation."""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "experiments" / "audit" / "masked_review.py"


class MaskedReviewTests(unittest.TestCase):
    def test_counts_reproduce_agreement_and_kappa(self):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT)], capture_output=True, timeout=60,
            text=True, encoding="utf-8", errors="replace")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("answers: 34  accept=25  reject=8  unsure=1", result.stdout)
        self.assertIn("review vs programmatic score: 19/33 agree, kappa=0.2759", result.stdout)
        self.assertIn("review vs early model review (25 early answers): 17/25 agree, kappa=0.0000",
                      result.stdout)
        self.assertIn("review vs later model review (9 later answers): 5/8 agree, kappa=0.0000",
                      result.stdout)


if __name__ == "__main__":
    unittest.main()
