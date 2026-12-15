"""Source, history, and package checks use synthetic local files only."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"skills/blackboard-assistant/scripts"))
import review_project as review
from rule_history import History


class ProjectTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.target = self.root/"test.zip"
        self.pack("report.pdf")
        self.history = self.root/"history"
        self.path = self.root/"rules.json"
        self.scope = {"section": "B"}
        (self.root/"predictions.csv").write_text("id,result\n")
        (self.root/"brief.md").write_text("Submit report.pdf.\n", encoding="utf8")
        (self.root/"notice.md").write_text(
            "B must add predictions.csv.\nB is exempt.\nReplace report.pdf with new.pdf.\n",
            encoding="utf8")
        self.report = self.rule("report","report.pdf","brief","Submit report.pdf.")
        self.csv = self.rule("csv","predictions.csv","notice","B must add predictions.csv.")
        self.csv["applies_if"] = {"section":"B"}
        self.data = dict(schema=1, course="Course", assignment="A1",
                         sources={"brief":"brief.md","notice":"notice.md"}, rules=[self.report])

    def rule(self, rid, name, source, quote):
        return dict(id=rid, strength="required", revision=1, deliverable="submission",
                    evidence=dict(source_id=source,quote=quote),check=dict(type="zip_entry",path=name))

    def pack(self,*names):
        with zipfile.ZipFile(self.target,"w") as z:
            for name in names:
                z.writestr(name,b"synthetic file")

    def run_review(self, save=True):
        self.path.write_text(json.dumps(self.data),encoding="utf8")
        return review.review(self.path,self.target,self.scope,self.root,self.history,save)

    def test_baseline_idempotence_and_repack(self):
        before = hashlib.sha256(self.target.read_bytes()).digest()
        self.assertEqual(self.run_review(False)["rules"][0]["change"],"baseline")
        self.assertFalse(self.history.exists())
        first = self.run_review()
        self.data["rules"].append(self.csv)
        new = self.run_review()
        self.assertEqual(first["recorded_snapshot"],new["previous_snapshot"])
        self.assertEqual(new["summary"]["verdict"],"fail")
        item = new["rules"][1]
        self.assertEqual((item["change"],item["evidence"]["line"]),("added",1))
        self.assertTrue(item["in_workdir"])
        self.assertEqual(before, hashlib.sha256(self.target.read_bytes()).digest())
        self.pack("report.pdf","predictions.csv")
        fixed = self.run_review()
        self.assertEqual(fixed["summary"]["verdict"],"pass")
        self.assertEqual(fixed["history_status"],"unchanged")
        self.assertEqual(fixed["recorded_snapshot"],new["recorded_snapshot"])

    def test_modified_rule_rechecks_same_archive(self):
        self.run_review()
        self.report.update(check=dict(type="zip_entry",path="new.pdf"),
                           evidence=dict(source_id="notice", quote="Replace report.pdf with new.pdf."))
        with self.assertRaises(ValueError):
            self.run_review()
        self.report["revision"] += 1
        result = self.run_review()["rules"][0]
        self.assertEqual((result["change"],result["previous_status"],result["status"]),
                         ("modified","PASS","FAIL"))

    def test_scope_and_assignment_do_not_mix(self):
        self.run_review()
        self.data["rules"].append(self.csv)
        self.scope["section"]="A"
        a = self.run_review()
        self.assertIsNone(a["previous_snapshot"])
        self.assertEqual(a["rules"][1]["status"],"N/A")
        self.scope={}
        self.assertEqual(self.run_review()["summary"]["verdict"],"unknown")
        self.data["assignment"]="A2"
        self.assertIsNone(self.run_review()["previous_snapshot"])

    def test_omitted_not_withdrawn(self):
        self.data["rules"].append(self.csv)
        first = self.run_review()
        self.data["rules"].pop()
        for _ in range(2):
            omitted = self.run_review()
            self.assertEqual(omitted["summary"]["verdict"],"unknown")
            self.assertEqual(omitted["history_status"],"held_for_review")
            self.assertEqual(omitted["previous_snapshot"],first["recorded_snapshot"])
        self.data["withdrawn"] = [dict(id="csv",evidence=dict(source_id="notice",quote="B is exempt."))]
        approved = self.run_review()
        self.assertEqual(approved["summary"]["verdict"],"pass")
        self.assertEqual(approved["rules"][1]["change"],"withdrawn")
        self.assertEqual(self.run_review()["history_status"],"unchanged")

    def test_dispute_does_not_advance_snapshot(self):
        ref = self.run_review()
        self.csv["conflict"]=dict(source_id="notice",quote="B is exempt.")
        self.data["rules"].append(self.csv)
        result = self.run_review()
        self.assertEqual(result["summary"]["verdict"],"unknown")
        self.assertEqual(result["rules"][1]["change"],"conflict")
        self.data["rules"].pop()
        self.assertEqual(self.run_review()["previous_snapshot"],ref["recorded_snapshot"])

    def test_untrusted_evidence_and_paths(self):
        self.report["evidence"]["quote"]="Never mentioned here"
        with self.assertRaises(ValueError):
            self.run_review()
        self.report["evidence"]["quote"]="Submit report.pdf."
        for path in ("../a","/abs","C:/fake","./","a:b"):
            self.report["check"]["path"]=path
            with self.assertRaises(ValueError):
                self.run_review()
        self.assertFalse(self.history.exists())

    def test_repeated_quote_needs_line_number(self):
        (self.root/"brief.md").write_text("Submit report.pdf.\nSubmit report.pdf.\n")
        with self.assertRaises(ValueError):
            self.run_review()
        self.report["evidence"]["line"]=2
        self.assertEqual(self.run_review()["rules"][0]["evidence"]["line"],2)

    def test_corrupt_snapshot_is_not_silently_replaced(self):
        result = self.run_review()
        h = History(self.history,self.data,self.scope)
        obj = h.objects / result["recorded_snapshot"]
        obj.write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            self.run_review()
        self.assertEqual(h.head.read_text("ascii").strip(),result["recorded_snapshot"])

    def test_inspector_input_from_zip_and_outside(self):
        self.report["check"].update(type="pdf_pages",max_pages=2)
        with patch("review_project.importlib.import_module") as load:
            load.return_value.inspect_bytes.return_value = dict(status="PASS",observed={"pages":1},reason="OK")
            self.assertEqual(self.run_review(False)["summary"]["verdict"],"pass")
            load.return_value.inspect_bytes.assert_called_once_with(b"synthetic file",self.report["check"])
            self.report["check"]["in"]="workdir"
            self.assertEqual(self.run_review(False)["summary"]["verdict"],"fail")

    def test_size_limit_and_unavailable_module(self):
        self.report["check"].update(type="pdf_heading",heading="Intro")
        with patch("review_project.importlib.import_module",side_effect=ImportError):
            self.assertEqual(self.run_review(False)["summary"]["verdict"],"unknown")
        with patch.object(review,"MAX_BYTES",2), patch("review_project.importlib.import_module") as load:
            self.assertEqual(self.run_review(False)["summary"]["verdict"],"unknown")
            load.return_value.inspect_bytes.assert_not_called()

    def test_unreadable_zip_and_advice(self):
        self.csv["strength"]="suggested"
        self.data["rules"].append(self.csv)
        self.assertEqual(self.run_review()["summary"]["verdict"],"pass")
        self.target.write_bytes(b"unreadable")
        self.assertEqual(self.run_review()["summary"]["verdict"],"unknown")
