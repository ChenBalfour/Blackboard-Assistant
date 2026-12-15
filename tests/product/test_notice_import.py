"""The reference checklist here is synthetic and developer-authored."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
import zipfile
import runpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills/blackboard-assistant/scripts"))
from extract_brief import extract
from review_project import review
from project_report import format_report

BRIEF = "Posted: 2026-11-01 12:00+08:00\nRequired at the ZIP root: `report.pdf`.\n"
NOTICE = ("Section B only: Required at the ZIP root: `predictions.csv`.\n"
          "Recommended at the ZIP root: `notes.txt`.\n"
          "Section B only: Effective: 2026-12-01 12:00Z\n"
          "Section B only: Due: 2026-12-17 17:00+08:00\nLate until: 2026-12-18 09:00+08:00")


class ImportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.target = self.root/"package.zip"
        with zipfile.ZipFile(self.target,"w") as z:
            z.writestr("report.pdf", b"synthetic")
        self.manifest = self.root/"manifest.json"

    def read(self, notice=NOTICE):
        sources = [self.root / s for s in ("brief.md", "notice.md")]
        for p, text in zip(sources, [BRIEF, notice]):
            p.write_text(text, encoding="utf8")
        doc = extract("Demo", "One", sources, base=self.root)
        self.manifest.write_text(json.dumps(doc), encoding="utf8")
        return doc

    def test_checklist_before_any_execution(self):
        doc = self.read()
        self.assertEqual([(r["id"],r["strength"],r["evidence"]["line"]) for r in doc["rules"]],
                         [("all/report.pdf","required",2),("section.B/predictions.csv","required",1),
                          ("all/notes.txt","suggested",2)])
        self.assertEqual([e["kind"] for e in doc["events"]],["published","effective","deadline","late_until"])
        self.assertFalse(doc["unresolved"])

    def test_scope_and_utc(self):
        self.read()
        a,b,u = [review(self.manifest,self.target,s) for s in ({"section":"A"},{"section":"B"},{})]
        self.assertEqual([x["summary"]["verdict"] for x in (a,b,u)], ["pass","fail","unknown"])
        self.assertEqual(b["events"][2]["utc"],"2026-12-17T09:00:00+00:00")
        self.assertEqual(b["timeliness"],"unverified")
        self.assertEqual(a["events"][2]["status"],"N/A")
        self.assertEqual(u["events"][2]["status"],"UNKNOWN")
        self.assertIn("时间记录",format_report(b))

    def test_uncertain_and_conflicting_deadlines(self):
        for note in ["Due: 2026-12-12 19:00","Due: 2026-12-30 20:00-00:00","Due: tomorrow",
                     "Due: 2026-12-12 10:00Z\nDue: 2026-12-12 19:00Z"]:
            self.read(note)
            out = review(self.manifest,self.target,{})
            self.assertTrue(all(e["status"] == "UNKNOWN" for e in out["events"] if e["kind"]=="deadline"))

    def test_conflict_and_unsupported_line_do_not_clear(self):
        for note in ["Recommended at the ZIP root: `report.pdf`.", "Explain all missing data."]:
            self.read(note)
            out = review(self.manifest,self.target,{},history=self.root/"history",record=True)
            self.assertEqual(out["summary"]["verdict"],"unknown")
            self.assertEqual(out["history_status"],"held_for_review")

    def test_event_text_cannot_be_silently_edited(self):
        doc = self.read()
        doc["events"][0]["value"]="2027-01-01 00:00Z"
        self.manifest.write_text(json.dumps(doc),encoding="utf8")
        with self.assertRaises(ValueError):
            review(self.manifest,self.target,{})

    def test_client_transfer_without_new_checker(self):
        replay = runpy.run_path(str(ROOT/"examples/notice_review/demo.py"))["replay"]
        for client in (False,True):
            changed, fixed = replay(client)
            self.assertEqual(changed["rules"][1]["change"], "added")
            self.assertEqual(fixed["summary"]["verdict"], "pass")
