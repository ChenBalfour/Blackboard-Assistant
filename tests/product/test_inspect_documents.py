"""Static inspections on synthetic byte streams only."""
from io import BytesIO
import hashlib
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"skills/blackboard-assistant/scripts"))
import inspect_notebook as nb
import inspect_pdf as pdf

try:
    import pypdf
except ImportError:
    pypdf = None


class NotebookTests(unittest.TestCase):
    def setUp(self):
        self.cells=[dict(id="title",cell_type="markdown",metadata={},source=["# Results\n"]),
                    dict(id="fit",cell_type="code",source="raise Exception('must never run')",
                         metadata={"tags":["plot"]},execution_count=3,outputs=[])]

    def check(self,status,**spec):
        raw=json.dumps(dict(nbformat=4,cells=self.cells)).encode()
        result=nb.inspect_bytes(raw,dict(type="notebook_cell",**spec))
        self.assertEqual(result["status"],status,result)
        return result["observed"]

    def test_output_must_be_requested(self):
        self.check("PASS",cell_id="fit")
        self.check("FAIL",tag="plot",require_output=True)
        self.cells[1]["outputs"]=[dict(output_type="stream",text=["OK\n"])]
        self.check("PASS",tag="plot",require_output=True)
        self.cells[1]["outputs"]=[dict(output_type="error")]
        self.check("FAIL",cell_id="fit",forbid_errors=True)
        self.check("PASS",cell_id="fit")

    def test_headings_and_duplicates(self):
        self.assertEqual(self.check("PASS",heading="Results")["positions"],[1])
        self.check("FAIL",heading="Methods")
        self.cells.append(dict(self.cells[0]))
        self.check("UNKNOWN",heading="Results")
        self.check("UNKNOWN",cell_id="title")
        self.check("UNKNOWN",heading="Results",tag="plot")

    def test_code_fence_is_not_a_heading(self):
        self.cells[0]["source"]="~~~\n# Results\n~~~\n"
        self.check("FAIL",heading="Results")
        self.check("UNKNOWN",heading="")

    def test_invalid(self):
        for raw in (b"bad",b"{}",b'{"nbformat":3}'):
            self.assertEqual(nb.inspect_bytes(raw,dict(type="notebook_cell",tag="plot"))["status"],"UNKNOWN")
        self.cells[1]["outputs"]=[{"output_type":"made-up"}]
        self.check("UNKNOWN",cell_id="fit",require_output=True)


@unittest.skipUnless(pypdf,"Optional pypdf")
class PdfTests(unittest.TestCase):
    def build(self, pages, encrypted=False):
        from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
        writer=pypdf.PdfWriter()
        for width,height,rotation,line in pages:
            page=writer.add_blank_page(width=width*72/25.4,height=height*72/25.4)
            if rotation:
                page.rotate(rotation)
            if line:
                font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),
                                       NameObject("/Subtype"):NameObject("/Type1"),
                                       NameObject("/BaseFont"):NameObject("/Helvetica")})
                page[NameObject("/Resources")]=DictionaryObject({
                    NameObject("/Font"):DictionaryObject({NameObject("/F1"):font})})
                content=DecodedStreamObject()
                content.set_data(f"BT /F1 16 Tf 50 100 Td ({line}) Tj ET".encode())
                page[NameObject("/Contents")]=content
        if encrypted:
            writer.encrypt("test")
        stream=BytesIO()
        writer.write(stream)
        return stream.getvalue()

    def check(self,data,status,**spec):
        original=hashlib.sha256(data).digest()
        result=pdf.inspect_bytes(data,spec)
        self.assertEqual(result["status"],status,result)
        self.assertEqual(hashlib.sha256(data).digest(),original)
        return result["observed"]

    def test_limits(self):
        data=self.build([(210,297,0,None)]*2)
        self.check(data,"PASS",type="pdf_pages",max_pages=2)
        self.check(data,"FAIL",type="pdf_pages",max_pages=1)
        self.check(data,"UNKNOWN",type="pdf_pages",max_pages=2,exclude_appendix=True)
        self.check(data,"UNKNOWN",type="pdf_pages",max_pages=0)

    def test_dimensions(self):
        spec=dict(type="pdf_size",width_mm=210,height_mm=297)
        data=self.build([(210,297,90,None),(210.2,297,0,None)])
        self.check(data,"PASS",**spec)
        self.assertEqual(self.check(data,"FAIL",orientation="portrait",**spec)["mismatched_pages"],[1])
        mixed=self.build([(210,297,0,None),(420,594,0,None)])
        self.assertEqual(self.check(mixed,"FAIL",**spec)["mismatched_pages"],[2])

    def test_line_extraction(self):
        data=self.build([(210,297,0,"Results   and Methods")])
        self.check(data,"FAIL",type="pdf_heading",heading="Results")
        self.assertEqual(self.check(data,"PASS",type="pdf_heading",
                                    heading="Results and Methods")["matched_pages"],[1])
        blank=self.build([(210,297,0,None)])
        self.check(blank,"UNKNOWN",type="pdf_heading",heading="Intro")

    def test_encrypted_and_damaged(self):
        self.check(self.build([(210,297,0,None)],True),"UNKNOWN",type="pdf_pages",max_pages=2)
        self.check(b"invalid","UNKNOWN",type="pdf_pages",max_pages=2)
