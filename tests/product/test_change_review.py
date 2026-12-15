"""Post-study changes and ZIP checker compatibility tests."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills/blackboard-assistant"
REF = SKILL / "references"
sys.path.insert(0, str(SKILL / "scripts"))
import check_update as update


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.zip = self.root / "final.zip"
        self.initial = REF / "initial.json"
        self.revised = REF / "revised.json"
        self.pack("report.pdf")

    def pack(self, *paths):
        with zipfile.ZipFile(self.zip, "w") as f:
            for name in paths:
                f.writestr(name,b"example")

    def check(self,section="B"):
        return update.review(self.initial,self.revised,self.zip,
                             {"section":section} if section else {},self.root)

    def test_new_obligation_not_packaged(self):
        (self.root/"predictions.csv").write_bytes(b"copy")
        before = self.zip.read_bytes()
        output=self.check()
        self.assertEqual(output["changed_rules"],["predictions"])
        self.assertEqual(output["summary"]["blocking_failures"],["predictions"])
        self.assertTrue(output["rules"][1]["in_workdir"])
        self.assertIn("Repack",output["rules"][1]["action"])
        self.assertEqual(before,self.zip.read_bytes())
        self.pack("report.pdf","predictions.csv")
        self.assertEqual(self.check()["summary"]["verdict"],"pass")

    def test_scope(self):
        self.assertEqual(self.check("A")["rules"][1]["status"],"N/A")
        self.assertEqual(self.check("A")["summary"]["verdict"],"pass")
        self.assertEqual(self.check(None)["summary"]["verdict"],"unknown")

    def test_directory_is_not_a_file(self):
        self.pack("report.pdf/","other/report.pdf")
        result=self.check("A")["rules"][0]
        self.assertEqual(result["status"],"FAIL")
        self.assertEqual(result["other_locations"],["other/report.pdf"])

    def test_missing_and_unreadable(self):
        self.zip.write_bytes(b"broken")
        self.assertEqual(self.check()["summary"]["verdict"],"unknown")
        self.zip.unlink()
        self.assertEqual(self.check()["summary"]["verdict"],"unknown")

    def test_omission_does_not_revoke(self):
        out=update.review(self.revised,self.initial,self.zip,{"section":"B"})
        self.assertEqual(out["omitted_rules_to_confirm"],["predictions"])
        self.assertEqual(out["summary"]["verdict"],"unknown")

    def test_changed_path_and_revision(self):
        new=json.loads(self.initial.read_text("utf-8"))
        new[0].update(revision=2,check={"type":"zip_entry","path":"revised.pdf"})
        self.revised=self.root/"rules.json"
        self.revised.write_text(json.dumps(new))
        item=self.check()["rules"][0]
        self.assertEqual((item["change"],item["previous_status"],item["status"]),("modified","PASS","FAIL"))

    def test_bad_path_or_duplicate_id(self):
        rule=json.loads(self.initial.read_text("utf-8"))[0]
        self.revised=self.root/"rules.json"
        self.revised.write_text(json.dumps([rule,rule]))
        with self.assertRaises(ValueError):
            self.check()
        rule["check"]["path"]="../outside.txt"
        self.revised.write_text(json.dumps([rule]))
        with self.assertRaises(ValueError):
            self.check()

    def test_same_rule_has_same_result_in_both_review_modes(self):
        for entry, path, expected in [
            ("plots/", "plots/", "PASS"),
            ("plots/file.png", "plots/", "PASS"),
            ("plots2/chart.png", "plots/", "FAIL"),
            ("plots", "plots/", "FAIL"),
            ("report.pdf/", "report.pdf", "FAIL"),
            ("report.pdf/child", "report.pdf", "FAIL"),
            ("./report.pdf", "report.pdf", "PASS"),
            ("report.pdf" + chr(92), "report.pdf", "FAIL"),
        ]:
            with self.subTest(entry=entry, rule=path):
                self.pack(entry)
                original = update.digest(self.zip)
                self.assertEqual(update.zip_status(path, self.zip)["status"], expected)
                self.assertEqual(update.checks.check_zip_entry(path, self.zip)["status"], expected)
                self.assertEqual(original, update.digest(self.zip))
