"""Regression tests for the anonymized, offline evidence tables."""
import csv
from pathlib import Path
import sys
import unittest

AUDIT = Path(__file__).resolve().parents[1] / "experiments/audit"
sys.path.insert(0, str(AUDIT))
from compare_pairs import outputs, match
from map_groups import mapping
from plot_strata import render


class EvidenceTests(unittest.TestCase):
    def test_groups_match_prompts(self):
        with (AUDIT/"groups.csv").open(encoding="utf-8",newline="") as f:
            self.assertEqual(list(csv.DictReader(f)), [{k:str(v) for k,v in row.items()} for row in mapping()])

    def test_pair_accounting(self):
        pairs = outputs()["matched"]
        for row in pairs:
            self.assertEqual(row["both_pass"] + row["gained"] + row["lost"] + row["neither_pass"],
                             row["attempts"])
            self.assertEqual(row["alternative_pass"] - row["reference_pass"], row["net"])
        both = next(r for r in pairs if r["study"]=="transfer" and r["answered"]=="both")
        self.assertEqual([both[k] for k in ("attempts","reference_pass","alternative_pass","gained","lost")],
                         [30,24,24,2,2])

    def test_missing_repeat_and_duplicate_are_rejected(self):
        a = dict(task="t01",repeat=0,condition="A")
        b = dict(task="t01",repeat=1,condition="B")
        for data in ([a,b], [a,a,b], [a]):
            with self.assertRaises(ValueError):
                match(data, "A", "B")

    def test_figure_matches_counts(self):
        self.assertEqual((AUDIT/"strata.svg").read_text("utf-8"), render())
