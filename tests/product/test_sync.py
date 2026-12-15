"""Offline tests of the actual CLI using only the shared synthetic pilot inputs."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "experiments" / "pilot" / "fixture"
SCRIPTS = ROOT / "skills" / "blackboard-assistant" / "scripts"
PREVIOUS = FIXTURE / "last-week" / "template.ipynb"
CURRENT = FIXTURE / "teacher-current" / "template.ipynb"
ITEM = "assignments/template.ipynb"


class SyncTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.course = Path(scratch.name).resolve() / "course"
        self.local = self.course / ITEM
        self.local.parent.mkdir(parents=True)
        self.history = json.loads((FIXTURE / "last-week" / "history.json").read_text("utf-8"))
        self.assertEqual(hashlib.sha256(PREVIOUS.read_bytes()).hexdigest(),
                         self.history["teacher_sha256"])
        self.assertEqual(self.history["item"], ITEM)
        self.assertEqual(self.sync(PREVIOUS)["status"], "added")
        self.assertEqual(self.cli("history", self.course), [self.history])
        shutil.copyfile(FIXTURE / "course" / ITEM, self.local)
        self.student_bytes = self.local.read_bytes()

    def cli(self, *args, expect_error=False):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "sync_attachment.py"), *map(str, args)],
            capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, int(expect_error), result.stderr)
        return json.loads(result.stderr if expect_error else result.stdout)

    def sync(self, source):
        return self.cli("save", self.course, source, ITEM)

    def test_unchanged_teacher_preserves_notes(self):
        self.assertEqual(self.sync(PREVIOUS)["status"], "local_edits_preserved")
        self.assertEqual(self.local.read_bytes(), self.student_bytes)

    def test_changed_teacher_saves_both_versions(self):
        result = self.sync(CURRENT)
        self.assertEqual(result["status"], "updated")
        self.assertTrue(result["local_edits_preserved"])
        self.assertEqual(self.local.read_bytes(), self.student_bytes)
        self.assertEqual(Path(result["path"]).read_bytes(), CURRENT.read_bytes())
        self.assertEqual(self.cli("history", self.course)[0]["teacher_sha256"],
                         hashlib.sha256(CURRENT.read_bytes()).hexdigest())

    def test_repeated_sync_reuses_version(self):
        first = self.sync(CURRENT)
        second = self.sync(CURRENT)
        self.assertEqual(second["status"], "unchanged")
        self.assertEqual(first["path"], second["path"])
        self.assertEqual(len(list(self.local.parent.glob("*.ipynb"))), 2)

    def test_missing_teacher_copy_is_restored(self):
        copy = Path(self.sync(CURRENT)["path"])
        copy.unlink()
        result = self.sync(CURRENT)
        self.assertEqual(result["status"], "restored")
        self.assertEqual(Path(result["path"]).read_bytes(), CURRENT.read_bytes())
        self.assertEqual(self.local.read_bytes(), self.student_bytes)

    def test_login_page_does_not_replace_notebook(self):
        download = self.course / "download"
        download.write_text("<html>Sign in</html>", encoding="utf-8")
        error = self.cli("save", self.course, download, ITEM, expect_error=True)
        self.assertEqual(error["status"], "error")
        self.assertEqual(self.local.read_bytes(), self.student_bytes)
        self.assertEqual(self.cli("history", self.course), [self.history])

    def test_path_outside_course_is_rejected(self):
        error = self.cli("save", self.course, CURRENT, "../outside.ipynb", expect_error=True)
        self.assertEqual(error["status"], "error")
        self.assertFalse((self.course.parent / "outside.ipynb").exists())


if __name__ == "__main__":
    unittest.main()
