import importlib.util
import itertools
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("sensitivity", Path(__file__).resolve().parents[2]/"experiments/audit/robustness.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class SensitivityTest(unittest.TestCase):
    def test_exact_swaps(self):
        vals = [-1, 0, 2, 1, 1]
        totals = [sum(x*y for x,y in zip(vals,sign)) for sign in itertools.product([-1,1],repeat=len(vals))]
        tail = sum(abs(x) >= abs(sum(vals)) for x in totals) / len(totals)
        self.assertEqual(mod.swaps(vals), tail)
        self.assertEqual(mod.swaps([0,0]),1)

    def test_release_data(self):
        d = mod.contrast("transfer-trials", "skill-v2", "v3a", 20)
        self.assertEqual(d["lower_mean_token_tasks"],20)
        self.assertEqual(d["both_completed"],30)
        self.assertEqual(d["steps"],{-1:1,0:12,1:5,2:2})
        self.assertEqual(d["leave_one_out_pp"],[15.79,23.68])
        self.assertEqual(d["swap_tail"],0.05469)
        self.assertEqual(d["tokens_when_both_answer"],[18243,10514])
