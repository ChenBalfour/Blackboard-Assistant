"""Exercise the real pilot and locally generated notices without network access."""
from pathlib import Path
from contextlib import closing
import json
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills/blackboard-assistant/scripts"))
import sync_attachment as sync
import teacher_versions as vault
from rule_history import evidence_bundle

FIX = ROOT / "experiments/pilot/fixture"
ITEM = "assignments/template.ipynb"
PREV, NEXT = [FIX / folder / "template.ipynb" for folder in ("last-week","teacher-current")]


class TeacherTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.working = self.root / ITEM

    def save(self, source, item=ITEM):
        return sync.sync(self.root, source, item, course="Demo", source_label="Week 3")

    def test_three_way_pilot(self):
        self.save(PREV)
        shutil.copyfile(FIX / "course" / ITEM, self.working)
        prior = self.working.read_bytes()
        result = self.save(NEXT)
        self.assertTrue(result["local_edits_preserved"])
        diff = vault.compare(self.root, ITEM, 1, 2, self.working)
        self.assertIn("mean", diff["teacher_changes"])
        self.assertIn("notes", diff["working_changes"])
        self.assertEqual(self.working.read_bytes(), prior)
        self.assertEqual(vault.original(self.root, vault.versions(self.root, ITEM)[0], "Demo"),
                         PREV.read_bytes())
        doc = json.loads(prior)
        doc["cells"][1]["source"] = ["own calculation"]
        self.working.write_text(json.dumps(doc), encoding="utf-8")
        self.assertIn("mean", vault.compare(self.root, ITEM, 1, 2, self.working)["conflicts"])

    def test_no_opt_in_means_hash_only(self):
        sync.sync(self.root, PREV, ITEM)
        self.assertEqual(vault.versions(self.root, ITEM)[0]["state"], "hash_only")
        self.working.write_bytes(b"my edits")
        self.save(NEXT)
        rows = vault.versions(self.root, ITEM)
        self.assertEqual([r["state"] for r in rows], ["hash_only", "verified"])
        with self.assertRaises(ValueError):
            vault.original(self.root, rows[0], "Demo")

    def test_dedup_reversion_and_rollback(self):
        first = self.save(PREV)
        self.assertEqual(self.save(PREV)["teacher_version"], first["teacher_version"])
        with patch.object(sync, "save", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.save(NEXT)
        self.assertEqual(len(vault.versions(self.root, ITEM)), 1)
        self.assertEqual(sync.read_history(self.root)[0]["teacher_sha256"], first["teacher_sha256"])
        self.save(NEXT)
        self.assertEqual(self.save(PREV)["teacher_version"]["revision"], 3)
        with closing(sqlite3.connect(self.root/vault.DB)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM teacher_objects").fetchone()[0], 2)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM teacher_objects")

    def test_corruption_is_detected_before_advancing(self):
        self.save(PREV)
        with closing(sqlite3.connect(self.root/vault.DB)) as db, db:
            db.execute("DROP TRIGGER guard_teacher_objects_UPDATE")
            db.execute("UPDATE teacher_objects SET content=?", (b"damaged",))
        with self.assertRaisesRegex(ValueError, "damaged"):
            self.save(NEXT)
        with self.assertRaisesRegex(ValueError, "damaged"):
            vault.versions(self.root, ITEM)

    def test_bind_quoted_text_to_teacher_revision(self):
        data = self.root / "download"
        data.write_bytes(b"Submit x.\n")
        source = self.save(data, "brief.md")["teacher_version"]
        (self.root / "brief.md").write_bytes(b"Student notes")
        path = self.root / "manifest.json"
        manifest = dict(course="Demo", assignment="A", schema=1, sources={"brief":source},
                        rules=[dict(id="x", evidence=dict(source_id="brief", quote="Submit x."))])
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(ValueError):
            evidence_bundle(path)
        doc, _ = evidence_bundle(path, self.root)
        self.assertEqual(doc["rules"][0]["evidence"]["teacher_version"]["revision"], 1)
        for bad in [dict(source, revision=2), dict(source, sha256="a"*64)]:
            with self.assertRaises(ValueError):
                vault.original(self.root, bad, "Demo")
        with self.assertRaises(ValueError):
            vault.original(self.root, source, "Wrong course")
