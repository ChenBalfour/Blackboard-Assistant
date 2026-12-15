"""Exercise the packaged CLI and its read-only default in an actual temporary project."""
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys
import json
import zipfile

SCRIPTS=Path(__file__).resolve().parents[2]/"skills/blackboard-assistant/scripts"


class ReportTests(unittest.TestCase):
    def test_render_missing_item(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            source=folder/"notice.md"
            source.write_text("Submit sample.csv at the root.\n",encoding="utf8")
            manifest=dict(schema=1, course="Test", assignment="A1",sources={"n":"notice.md"},
                          rules=[dict(id="csv",strength="required",revision=1,deliverable="zip",
                                      check=dict(type="zip_entry",path="sample.csv"),
                                      evidence=dict(source_id="n",quote="Submit sample.csv at the root."))])
            (folder/"rules.json").write_text(json.dumps(manifest),encoding="utf8")
            (folder/"sample.csv").write_bytes(b"one,two\n")
            with zipfile.ZipFile(folder/"project.zip","w") as z:
                z.writestr("other.txt","example")
            args=[sys.executable,"-B",str(SCRIPTS/"review_project.py"),"--target","project.zip",
                  "--manifest","rules.json","--workdir",".","--history","changes"]
            def run(*extra):
                result=subprocess.run([*args,*extra],cwd=folder,capture_output=True)
                self.assertEqual(result.returncode,1,result.stderr)
                return result.stdout.decode("utf8")
            self.assertEqual(json.loads(run())["summary"]["blocking_failures"],["csv"])
            text=run("--format","markdown")
            for phrase in ["有必交项未满足","重新打包","n L1","sample.csv"]:
                self.assertIn(phrase,text)
            self.assertFalse((folder/"changes").exists())
