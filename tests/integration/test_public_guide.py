"""Verify the public examples from a standalone skill copy in a fresh course folder."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "blackboard-assistant"
SAMPLE = ROOT / "examples" / "zip_review" / "rules.json"


class PublicGuideTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.course = Path(tmp.name) / "my course"
        self.skill = self.course / ".agents" / "skills" / SKILL.name
        shutil.copytree(SKILL, self.skill)
        self.archive = self.course / "submission.zip"
        with zipfile.ZipFile(self.archive, "w") as package:
            package.writestr("report.pdf", b"synthetic path check")

    def cli(self, script, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-B", str(self.skill / "scripts" / script), *args],
            cwd=self.course, capture_output=True, encoding="utf-8", timeout=30,
        )
        self.assertEqual(result.returncode, expected, result.stderr or result.stdout)
        return result.stdout

    def test_installation_and_sample_manifest(self):
        self.assertEqual((ROOT / "LICENSE").read_bytes(), (self.skill / "LICENSE").read_bytes())
        self.assertIn("name: " + self.skill.name, (self.skill / "SKILL.md").read_text("utf8"))
        self.assertIn("$" + self.skill.name, (self.skill / "agents/openai.yaml").read_text("utf8"))
        initial = self.archive.read_bytes()
        args = ("--manifest", str(SAMPLE), "--target", self.archive.name)
        for scope, code, verdict in [(("section=B",), 1, "fail"), (("section=A",), 0, "pass"), ((), 3, "unknown")]:
            extra = ("--scope", *scope) if scope else ()
            response = self.cli("review_project.py", *args, *extra, expected=code)
            self.assertEqual(json.loads(response)["summary"]["verdict"], verdict)
        self.assertEqual(self.archive.read_bytes(), initial)

    def test_guide_import_and_recheck(self):
        brief = "Required at the ZIP root: `report.pdf`.\n"
        notice = ("Section B only: Required at the ZIP root: `predictions.csv`.\n"
                  "Section B only: Due: 2026-12-17 17:00+08:00\n")
        for name, text in [("brief.md", brief), ("notice.md", notice)]:
            (self.course / name).write_text(text, encoding="utf8")
        draft = self.cli("extract_brief.py", "--course", "DATA3020", "--assignment", "A3",
                         "brief.md", "notice.md")
        manifest = json.loads(draft)
        self.assertEqual([len(manifest[k]) for k in ("rules", "events", "unresolved")], [2, 1, 0])
        (self.course / "manifest.json").write_bytes(draft.encode("utf-8-sig"))
        args = ("--manifest", "manifest.json", "--target", self.archive.name, "--scope", "section=B")
        report = self.cli("review_project.py", *args, "--format", "markdown", expected=1)
        self.assertIn("Blackboard Assistant", report)
        self.assertIn("predictions.csv", report)
        with zipfile.ZipFile(self.archive, "a") as package:
            package.writestr("predictions.csv", b"synthetic")
        response = json.loads(self.cli("review_project.py", *args))
        self.assertEqual(response["summary"]["verdict"], "pass")
        self.assertEqual(response["history_status"], "read_only")
        self.assertEqual(response["timeliness"], "unverified")
