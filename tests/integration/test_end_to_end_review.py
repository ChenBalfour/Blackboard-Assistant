"""Check the interface boundary with real prepared artifacts in a ZIP."""
import json
import io
from pathlib import Path
import sys
import tempfile
import unittest
import warnings
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"skills/blackboard-assistant/scripts"))
from review_project import review
from project_report import format_report

try:
    from pypdf import PdfWriter
except ImportError:
    PdfWriter=None


class EndToEndTests(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.archive=self.root/"work.zip"
        self.rules=self.root/"rules.json"
        self.specs=[]

    def rule(self,name,quote,spec):
        self.specs.append(dict(id=name,revision=1,strength="required",deliverable="zip",
                               evidence=dict(source_id="brief",quote=quote),check=spec))

    def check(self,members):
        (self.root/"brief.txt").write_text("\n".join(r["evidence"]["quote"] for r in self.specs),encoding="utf8")
        doc=dict(schema=1,course="Demo",assignment="Local",sources={"brief":"brief.txt"},rules=self.specs)
        self.rules.write_text(json.dumps(doc),encoding="utf8")
        with zipfile.ZipFile(self.archive,"w") as z:
            for name,data in members:
                z.writestr(name,data)
        before=self.archive.read_bytes()
        result=review(self.rules,self.archive,{},self.root)
        self.assertEqual(before,self.archive.read_bytes())
        return result

    def test_duplicate_archive_members_and_bad_json(self):
        self.rule("nb","Include the chart cell.",dict(type="notebook_cell",path="model.ipynb",tag="chart"))
        self.rule("csv","Submit result.csv.",dict(type="zip_entry",path="result.csv"))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",UserWarning)
            out=self.check([("model.ipynb",b"{}"),("./model.ipynb",b"bad")])
        self.assertEqual(out["summary"]["verdict"],"fail")
        self.assertEqual(out["summary"]["pending_required"],["nb"])
        self.assertIn("unique",out["rules"][0]["reason"])

    def test_real_saved_output(self):
        self.rule("plot","Save plot results.",dict(type="notebook_cell",path="plot.ipynb",tag="chart",
                                                   require_output=True,forbid_errors=True))
        cell=dict(cell_type="code",id="plot",source="raise Exception()",metadata={"tags":["chart"]},
                  outputs=[dict(output_type="display_data",data={"text/plain":["  ","\n"]})])
        def check():
            data=json.dumps(dict(nbformat=4,nbformat_minor=5,cells=[cell]))
            return self.check([("plot.ipynb",data)])
        self.assertEqual(check()["summary"]["verdict"],"fail")
        cell["outputs"][0]["data"]={"text/plain":["done"]}
        result=check()
        self.assertEqual(result["summary"]["verdict"],"pass")
        self.assertIn("brief L1",format_report(result))

    @unittest.skipUnless(PdfWriter,"optional PDF dependency")
    def test_physical_pages_checked_even_when_heading_unreadable(self):
        self.rule("count","At most one page.",dict(type="pdf_pages",path="paper.pdf",max_pages=1))
        self.rule("intro","Include an Introduction.",dict(type="pdf_heading",path="paper.pdf",heading="Introduction"))
        writer=PdfWriter()
        for _ in range(2):
            writer.add_blank_page(width=600,height=700)
        stream=io.BytesIO()
        writer.write(stream)
        result=self.check([("paper.pdf",stream.getvalue())])
        self.assertEqual(result["summary"]["blocking_failures"],["count"])
        self.assertEqual(result["summary"]["pending_required"],["intro"])
        self.assertEqual(result["rules"][0]["observed"]["total_pages"],2)
        rendered=format_report(result)
        self.assertIn("必须处理",rendered)
        self.assertIn("需要确认",rendered)
