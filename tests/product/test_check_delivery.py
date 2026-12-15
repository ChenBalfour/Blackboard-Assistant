"""Offline tests of check_delivery.py using synthetic rules and packages."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "skills" / "blackboard-assistant" / "scripts" / "check_delivery.py"

REQUIRED_CSV = {
    "id": "a3.predictions",
    "revision": 2,
    "deliverable": "submission_zip",
    "strength": "required",
    "applies_if": {"section": "B"},
    "evidence": {"source_id": "notice-02", "location": "第 2 段",
                 "quote": "B 班须在提交压缩包根目录另附 predictions.csv。"},
    "check": {"type": "zip_entry", "path": "predictions.csv"},
}


class CheckDeliveryTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.target = self.root / "submission.zip"
        self.write_zip(["report.pdf"])
        self.workdir = self.root / "work"
        self.workdir.mkdir()

    def write_zip(self, entries, path=None):
        path = path or self.target
        with zipfile.ZipFile(path, "w") as archive:
            for name in entries:
                archive.writestr(name, name)

    def write_rules(self, rules):
        path = self.root / "rules.json"
        path.write_text(json.dumps(rules, ensure_ascii=False), encoding="utf-8")
        return path

    def invoke(self, *args):
        result = subprocess.run(
            [sys.executable, "-B", str(CHECKER), *map(str, args)],
            capture_output=True, timeout=15,
        )
        if result.returncode == 2:
            self.fail(result.stderr.decode("utf-8", "replace"))
        return result.returncode, json.loads(result.stdout)

    def test_missing_root_entry_fails(self):
        rules = self.write_rules([REQUIRED_CSV])
        code, out = self.invoke("--rules", rules, "--target", self.target,
                             "--scope", "section=B")
        self.assertEqual(code, 1)
        result = out["rules"][0]
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["missing_entry"], "predictions.csv")
        self.assertIn("report.pdf", result["observed_entries"])
        self.assertIn("predictions.csv", result["action"])
        self.assertEqual(result["source_id"], "notice-02")
        self.assertEqual(out["summary"]["verdict"], "fail")
        self.assertEqual(out["summary"]["blocking_failures"], ["a3.predictions"])

    def test_exempt_section_is_na(self):
        rules = self.write_rules([REQUIRED_CSV])
        code, out = self.invoke("--rules", rules, "--target", self.target,
                             "--scope", "section=A")
        self.assertEqual(code, 0)
        self.assertEqual(out["rules"][0]["status"], "N/A")
        self.assertEqual(out["summary"]["verdict"], "na")
        self.assertEqual(out["summary"]["blocking_failures"], [])

    def test_missing_scope_key_is_unknown(self):
        rules = self.write_rules([REQUIRED_CSV])
        code, out = self.invoke("--rules", rules, "--target", self.target)
        self.assertEqual(code, 3)
        self.assertEqual(out["rules"][0]["status"], "UNKNOWN")
        self.assertIn("section", out["rules"][0]["detail"])
        self.assertEqual(out["summary"]["verdict"], "unknown")
        self.assertEqual(out["summary"]["pending_required"], ["a3.predictions"])

    def test_unreadable_zip_is_unknown(self):
        bad = self.root / "bad.zip"
        bad.write_text("not a zip", encoding="utf-8")
        rules = self.write_rules([REQUIRED_CSV])
        code, out = self.invoke("--rules", rules, "--target", bad, "--scope", "section=B")
        self.assertEqual(code, 3)
        self.assertEqual(out["rules"][0]["status"], "UNKNOWN")
        self.assertEqual(out["summary"]["verdict"], "unknown")

    def test_missing_target_is_unknown(self):
        rules = self.write_rules([REQUIRED_CSV])
        code, out = self.invoke("--rules", rules, "--target", self.root / "nope.zip",
                             "--scope", "section=B")
        self.assertEqual(code, 3)
        self.assertEqual(out["rules"][0]["status"], "UNKNOWN")

    def test_fixed_package_passes(self):
        self.write_zip(["report.pdf", "predictions.csv"])
        rules = self.write_rules([REQUIRED_CSV])
        code, out = self.invoke("--rules", rules, "--target", self.target,
                             "--scope", "section=B")
        self.assertEqual(code, 0)
        self.assertEqual(out["rules"][0]["status"], "PASS")
        self.assertEqual(out["summary"]["verdict"], "pass")
        self.assertEqual(out["summary"]["passed_required"], 1)

    def test_nested_entry_does_not_satisfy_root_path(self):
        self.write_zip(["report.pdf", "sub/predictions.csv"])
        rules = self.write_rules([REQUIRED_CSV])
        code, out = self.invoke("--rules", rules, "--target", self.target,
                             "--scope", "section=B")
        self.assertEqual(out["rules"][0]["status"], "FAIL")

    def test_nested_rule_matches_nested_entry(self):
        rule = dict(REQUIRED_CSV)
        rule["id"] = "a3.subdir"
        rule["check"] = {"type": "zip_entry", "path": "sub/data.csv"}
        self.write_zip(["report.pdf", "sub/data.csv"])
        rules = self.write_rules([rule])
        code, out = self.invoke("--rules", rules, "--target", self.target,
                             "--scope", "section=B")
        self.assertEqual(out["rules"][0]["status"], "PASS")

    def test_file_exists_in_workdir(self):
        rule = {"id": "r1", "strength": "required",
                "evidence": {"source_id": "notice-01", "quote": "交 data.csv"},
                "check": {"type": "file_exists", "path": "data.csv"}}
        rules = self.write_rules([rule])
        code, out = self.invoke("--rules", rules, "--workdir", self.workdir)
        self.assertEqual(code, 1)
        self.assertEqual(out["rules"][0]["status"], "FAIL")
        (self.workdir / "data.csv").write_text("x", encoding="utf-8")
        code, out = self.invoke("--rules", rules, "--workdir", self.workdir)
        self.assertEqual(code, 0)
        self.assertEqual(out["rules"][0]["status"], "PASS")

    def test_optional_failure_never_blocks(self):
        rule = dict(REQUIRED_CSV)
        rule["strength"] = "bonus"
        rules = self.write_rules([rule])
        code, out = self.invoke("--rules", rules, "--target", self.target,
                             "--scope", "section=B")
        self.assertEqual(code, 0)
        self.assertEqual(out["rules"][0]["status"], "FAIL")
        self.assertEqual(out["summary"]["verdict"], "na")
        self.assertEqual(out["summary"]["blocking_failures"], [])
        self.assertIn("a3.predictions", out["summary"]["advisory"])

    def test_scope_list_membership(self):
        rule = dict(REQUIRED_CSV)
        rule["applies_if"] = {"section": ["B", "C"]}
        rules = self.write_rules([rule])
        code, out = self.invoke("--rules", rules, "--target", self.target,
                             "--scope", "section=C")
        self.assertEqual(code, 1)
        self.assertEqual(out["rules"][0]["status"], "FAIL")

    def test_suggested_and_required_mixed(self):
        suggested = dict(REQUIRED_CSV)
        suggested["id"] = "a3.readme"
        suggested["strength"] = "suggested"
        suggested["check"] = {"type": "zip_entry", "path": "README.txt"}
        self.write_zip(["report.pdf", "predictions.csv"])
        rules = self.write_rules([REQUIRED_CSV, suggested])
        code, out = self.invoke("--rules", rules, "--target", self.target,
                             "--scope", "section=B")
        self.assertEqual(code, 0)
        self.assertEqual(out["summary"]["verdict"], "pass")
        self.assertEqual(out["summary"]["blocking_failures"], [])
        self.assertIn("a3.readme", out["summary"]["advisory"])

    def test_invalid_rule_reports_error(self):
        rules = self.write_rules([{"id": "bad", "strength": "required",
                                   "check": {"type": "run_shell", "path": "x"}}])
        result = subprocess.run(
            [sys.executable, "-B", str(CHECKER), "--rules", str(rules),
             "--target", str(self.target)],
            capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stderr)["status"], "error")

    def test_single_rule_object_accepted(self):
        rules = self.write_rules(REQUIRED_CSV)
        code, out = self.invoke("--rules", rules, "--target", self.target,
                             "--scope", "section=A")
        self.assertEqual(out["rules"][0]["status"], "N/A")

    def test_malformed_scope_reports_error(self):
        rules = self.write_rules([REQUIRED_CSV])
        result = subprocess.run(
            [sys.executable, "-B", str(CHECKER), "--rules", str(rules),
             "--target", str(self.target), "--scope", "sectionB"],
            capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stderr)["status"], "error")


if __name__ == "__main__":
    unittest.main()
