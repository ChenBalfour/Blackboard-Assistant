"""Offline checks only. No credentials, saved human labels or API calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"
SKILL = ROOT/"skills/blackboard-assistant"
REF = SKILL/"references"
sys.path[:0] = [str(EXP/"followup"),str(EXP/"audit"),str(SKILL/"scripts")]
from budget import Ledger, StopBudget
from protocol import schemas, rule_status, Session
from analyze import paired
from review import agreement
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

    def test_local_cache_only_on_repetition(self):
        for variant,expect in [("v3a",False),("v3b",True),("v3c",True)]:
            session=Session(self.root,variant)
            self.assertFalse(session.call("list_zip",{"path":"final.zip"})[1])
            self.assertEqual(session.call("list_zip",{"path":"final.zip"})[1],expect)

    def test_schema_matches_packaged_artifact(self):
        schema=schemas("v3a")[-1]["function"]["parameters"]
        self.assertEqual(json.loads((REF/"run_checker.schema.json").read_text("utf-8")),schema)
        self.assertEqual(schemas("v3a"),schemas("typed-bare"))
        self.assertNotEqual(schemas("v3a"),schemas("skill-v2"))
        self.assertEqual(rule_status({"rules":json.loads(self.revised.read_text("utf8"))}),"valid")

    def test_shared_reservations_persist(self):
        first=Ledger(self.root,cap=30000)
        ident=first.reserve(100,"test")
        restarted=Ledger(self.root,cap=30000)
        with self.assertRaises(StopBudget):
            restarted.reserve(100,"will not fit")
        restarted.settle(ident,{"prompt_tokens":40,"completion_tokens":10,"total_tokens":50})
        self.assertEqual(Ledger(self.root).stats()["accounted"],50)

    def test_paired_bootstrap_keeps_repeats(self):
        rows=[dict(task="a",success=int(c=="new" and i==0),condition=c)
              for i in (0,1) for c in ("old","new")]
        result=paired(rows,"old","new")
        self.assertEqual(result["tasks"],1)
        self.assertEqual(result["delta_pp"],50)

    def test_agreement_handles_degenerate_cases(self):
        self.assertEqual(agreement([(True,True),(False,False)])["kappa"],1)
        self.assertIsNone(agreement([(True,True)])["kappa"])
        self.assertEqual(agreement([]),{"n":0})


if __name__=="__main__":
    unittest.main()
