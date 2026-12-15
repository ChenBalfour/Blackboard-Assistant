"""Regression tests for the read-only ZIP checks (Issue #3).

Assumptions recorded for behaviour the checker did not define before:

- ZIP entry names are compared after normalising backslashes to "/" and
  stripping leading "./" prefixes (existing behaviour).
- A rule path ending with "/" requires a directory. It is satisfied by an
  explicit directory entry ("results/") or by an implied directory (any entry
  under "results/"), because a legal ZIP may omit explicit directory entries.
- A rule path without a trailing "/" requires a real file entry. A directory
  entry with the same name ("predictions.csv/"), an entry nested under that
  name, and a sibling file in the working directory never satisfy it.
- file_exists stays file-only: a directory with the required name does not
  satisfy it.
- The checker never modifies its inputs: the target ZIP and the working
  directory keep the same SHA-256 before and after a check.

Observed on the ae88036 baseline before the fix committed next to this file:

- a ZIP that contains only the directory entry "predictions.csv/" was reported
  PASS for the file rule "predictions.csv";
- a legal ZIP with only "results/summary.csv" was reported FAIL for the
  directory rule "results/".
"""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "skills" / "blackboard-assistant" / "scripts" / "check_delivery.py"


class DeliveryRegressionTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.target = self.root / "submission.zip"
        self.workdir = self.root / "work"
        self.workdir.mkdir()
        self.write_zip(["report.pdf"])

    def write_zip(self, entries, path=None):
        path = path or self.target
        with zipfile.ZipFile(path, "w") as archive:
            for entry in entries:
                if isinstance(entry, tuple):
                    name, data = entry
                else:
                    name, data = entry, entry
                archive.writestr(name, data)

    def write_rules(self, rules):
        path = self.root / "rules.json"
        path.write_text(json.dumps(rules, ensure_ascii=False), encoding="utf-8")
        return path

    def invoke(self, *args):
        result = subprocess.run(
            [sys.executable, "-B", str(CHECKER), *map(str, args)],
            capture_output=True, timeout=15,
        )
        if result.returncode not in (0, 1, 3):
            self.fail(result.stderr.decode("utf-8", "replace"))
        return result.returncode, json.loads(result.stdout)

    @staticmethod
    def zip_rule(rule_id, path, strength="required", **extra):
        rule = {"id": rule_id, "strength": strength,
                "check": {"type": "zip_entry", "path": path}}
        rule.update(extra)
        return rule

    @staticmethod
    def sha256(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    # local copy is not ZIP evidence --------------------------------------

    def test_local_file_exists_but_is_missing_from_the_zip(self):
        (self.workdir / "predictions.csv").write_text("id,pred\n1,0.5\n", encoding="utf-8")
        rules = self.write_rules([self.zip_rule("a3.predictions", "predictions.csv")])
        code, out = self.invoke("--rules", rules, "--target", self.target,
                                "--workdir", self.workdir)
        self.assertEqual(code, 1)
        item = out["rules"][0]
        self.assertEqual(item["status"], "FAIL")
        self.assertEqual(item["missing_entry"], "predictions.csv")
        self.assertEqual(item["observed_entries"], ["report.pdf"])
        self.assertEqual(out["summary"]["blocking_failures"], ["a3.predictions"])

    # a directory entry cannot stand in for a file -------------------------

    def test_directory_entry_does_not_satisfy_file_rule(self):
        self.write_zip(["report.pdf", "predictions.csv/"])
        rules = self.write_rules([self.zip_rule("a3.predictions", "predictions.csv")])
        code, out = self.invoke("--rules", rules, "--target", self.target)
        self.assertEqual(code, 1)
        self.assertEqual(out["rules"][0]["status"], "FAIL")

    def test_nested_entry_under_the_root_name_is_not_a_file(self):
        self.write_zip(["report.pdf", "predictions.csv/inner.txt"])
        rules = self.write_rules([self.zip_rule("a3.predictions", "predictions.csv")])
        code, out = self.invoke("--rules", rules, "--target", self.target)
        self.assertEqual(code, 1)
        self.assertEqual(out["rules"][0]["status"], "FAIL")

    def test_explicit_directory_entry_does_not_satisfy_file_rule(self):
        self.write_zip(["report.pdf", "results/"])
        rules = self.write_rules([self.zip_rule("r.results", "results")])
        code, out = self.invoke("--rules", rules, "--target", self.target)
        self.assertEqual(code, 1)
        self.assertEqual(out["rules"][0]["status"], "FAIL")

    # directory requirements ----------------------------------------------

    def test_directory_rule_accepts_implied_directory(self):
        for entry in ("results/summary.csv", "results\\summary.csv"):
            self.write_zip(["report.pdf", entry])
            rules = self.write_rules([self.zip_rule("results.dir", "results/")])
            code, out = self.invoke("--rules", rules, "--target", self.target)
            self.assertEqual(code, 0, entry)
            self.assertEqual(out["rules"][0]["status"], "PASS", entry)

    def test_directory_rule_accepts_explicit_directory_entry(self):
        self.write_zip(["report.pdf", "results/", "results/summary.csv"])
        rules = self.write_rules([self.zip_rule("results.dir", "results/")])
        code, out = self.invoke("--rules", rules, "--target", self.target)
        self.assertEqual(code, 0)
        self.assertEqual(out["rules"][0]["status"], "PASS")

    def test_directory_rule_rejects_plain_file_and_missing_directory(self):
        self.write_zip(["report.pdf", "results"])
        rules = self.write_rules([self.zip_rule("results.dir", "results/")])
        code, out = self.invoke("--rules", rules, "--target", self.target)
        self.assertEqual(code, 1)
        self.assertEqual(out["rules"][0]["status"], "FAIL")

        self.write_zip(["report.pdf"])
        code, out = self.invoke("--rules", rules, "--target", self.target)
        self.assertEqual(code, 1)
        self.assertEqual(out["rules"][0]["status"], "FAIL")
        self.assertEqual(out["rules"][0]["missing_entry"], "results")

    def test_dot_and_backslash_prefixes_are_normalised(self):
        self.write_zip(["./report.pdf", "sub\\data.csv"])
        rules = self.write_rules([
            self.zip_rule("r.report", "report.pdf"),
            self.zip_rule("r.data", "sub/data.csv"),
        ])
        code, out = self.invoke("--rules", rules, "--target", self.target)
        self.assertEqual(code, 0)
        self.assertEqual([item["status"] for item in out["rules"]], ["PASS", "PASS"])

    # client batch scope replaces the course-section example --------------

    def test_client_batch_condition_applies_and_is_exempt(self):
        rule = self.zip_rule("co.forecast", "forecast.csv",
                             applies_if={"batch": "formal"})
        rules = self.write_rules([rule])

        code, out = self.invoke("--rules", rules, "--target", self.target,
                                "--scope", "batch=formal")
        self.assertEqual(code, 1)
        self.assertEqual(out["rules"][0]["status"], "FAIL")
        self.assertEqual(out["summary"]["blocking_failures"], ["co.forecast"])

        code, out = self.invoke("--rules", rules, "--target", self.target,
                                "--scope", "batch=pilot")
        self.assertEqual(code, 0)
        self.assertEqual(out["rules"][0]["status"], "N/A")
        self.assertEqual(out["summary"]["verdict"], "na")
        self.assertEqual(out["summary"]["blocking_failures"], [])

        code, out = self.invoke("--rules", rules, "--target", self.target)
        self.assertEqual(code, 3)
        self.assertEqual(out["rules"][0]["status"], "UNKNOWN")
        self.assertEqual(out["summary"]["verdict"], "unknown")
        self.assertEqual(out["summary"]["pending_required"], ["co.forecast"])

    # still read-only ------------------------------------------------------

    def test_checker_leaves_zip_and_working_files_unchanged(self):
        (self.workdir / "data.csv").write_text("x", encoding="utf-8")
        rules = self.write_rules([
            self.zip_rule("r.report", "report.pdf"),
            {"id": "r.data", "strength": "required",
             "check": {"type": "file_exists", "path": "data.csv"}},
            self.zip_rule("r.csv", "predictions.csv", applies_if={"section": "B"}),
        ])
        inputs = [self.target, self.workdir / "data.csv"]
        before = {str(path): self.sha256(path) for path in inputs}
        self.invoke("--rules", rules, "--target", self.target,
                    "--workdir", self.workdir, "--scope", "section=B")
        after = {str(path): self.sha256(path) for path in inputs}
        self.assertEqual(before, after)

    def test_file_exists_rejects_directory_with_the_required_name(self):
        (self.workdir / "data.csv").mkdir()
        rules = self.write_rules([{
            "id": "r.data", "strength": "required",
            "check": {"type": "file_exists", "path": "data.csv"},
        }])
        code, out = self.invoke("--rules", rules, "--workdir", self.workdir)
        self.assertEqual(code, 1)
        self.assertEqual(out["rules"][0]["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
