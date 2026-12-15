"""Edge-case static inspections on synthetic in-memory byte streams."""
from io import BytesIO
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


class NotebookEdgeTests(unittest.TestCase):
    def inspect(self, cells, minor=None, **spec):
        doc = dict(nbformat=4, cells=cells)
        if minor is not None:
            doc["nbformat_minor"] = minor
        data = json.dumps(doc).encode()
        return nb.inspect_bytes(data, dict(type="notebook_cell", **spec))

    def test_require_output_rejects_empty_saved_results(self):
        cell = dict(id="code", cell_type="code", metadata={}, source="print(1)", outputs=[])
        empty_outputs = (
            [dict(output_type="stream", text="   \n")],
            [dict(output_type="stream", text=["  ", "\n"])],
            [dict(output_type="display_data", data={"text/plain": "   "})],
            [dict(output_type="display_data", data={"text/plain": ["\n", "  \t"]})],
            [dict(output_type="execute_result", data={"text/plain": []})],
            [dict(output_type="execute_result", data={})],
        )
        for outputs in empty_outputs:
            cell["outputs"] = outputs
            result = self.inspect([cell], minor=5, cell_id="code", require_output=True)
            self.assertEqual(result["status"], "FAIL", result)
        real_outputs = (
            [dict(output_type="stream", text=["OK\n"])],
            [dict(output_type="display_data", data={"text/plain": ["real result\n"]})],
            [dict(output_type="execute_result", data={"image/png": "abc"})],
        )
        for outputs in real_outputs:
            cell["outputs"] = outputs
            result = self.inspect([cell], minor=5, cell_id="code", require_output=True)
            self.assertEqual(result["status"], "PASS", result)

    def test_legacy_missing_cell_ids_are_unknown(self):
        cells = [
            dict(cell_type="markdown", metadata={}, source="# Title\n"),
            dict(cell_type="code", metadata={}, source="x = 1", outputs=[]),
        ]
        self.assertEqual(self.inspect(cells, minor=4, cell_id="missing")["status"], "UNKNOWN")
        self.assertEqual(self.inspect(cells, minor=4, heading="Title")["status"], "PASS")
        identified = [
            dict(id="first", cell_type="markdown", metadata={}, source="# Title\n"),
            dict(id="second", cell_type="code", metadata={}, source="x = 1", outputs=[]),
        ]
        self.assertEqual(self.inspect(identified, minor=5, cell_id="missing")["status"], "FAIL")
        identified[1].pop("id")
        self.assertEqual(self.inspect(identified, minor=5, cell_id="missing")["status"], "UNKNOWN")

    def test_duplicate_heading_inside_one_cell_is_unknown(self):
        cell = dict(id="notes", cell_type="markdown", metadata={}, source="# Results\n\n# Results\n")
        result = self.inspect([cell], minor=5, heading="Results")
        self.assertEqual(result["status"], "UNKNOWN", result)
        cell["source"] = "# Results\n"
        self.assertEqual(self.inspect([cell], minor=5, heading="Results")["status"], "PASS")


@unittest.skipUnless(pypdf,"Optional pypdf")
class PdfEdgeTests(unittest.TestCase):
    def page_data(self, width_mm, height_mm, rotation=0, crop_mm=None, user_unit=None):
        from pypdf.generic import NameObject, NumberObject, RectangleObject
        writer = pypdf.PdfWriter()
        page = writer.add_blank_page(width=width_mm*72/25.4, height=height_mm*72/25.4)
        if crop_mm is not None:
            page.cropbox = RectangleObject([value*72/25.4 for value in crop_mm])
        if rotation:
            page.rotate(rotation)
        if user_unit is not None:
            page[NameObject("/UserUnit")] = NumberObject(user_unit)
        stream = BytesIO()
        writer.write(stream)
        return stream.getvalue()

    def content_page(self, lines, with_image=False):
        from pypdf.generic import (DecodedStreamObject, DictionaryObject,
                                   NameObject, NumberObject)
        writer = pypdf.PdfWriter()
        page = writer.add_blank_page(width=210*72/25.4, height=297*72/25.4)
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica")})
        resources = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        parts = []
        if with_image:
            image = DecodedStreamObject()
            image[NameObject("/Type")] = NameObject("/XObject")
            image[NameObject("/Subtype")] = NameObject("/Image")
            image[NameObject("/Width")] = NumberObject(1)
            image[NameObject("/Height")] = NumberObject(1)
            image[NameObject("/ColorSpace")] = NameObject("/DeviceGray")
            image[NameObject("/BitsPerComponent")] = NumberObject(8)
            image.set_data(b"\x00")
            resources[NameObject("/XObject")] = DictionaryObject({
                NameObject("/Im1"): image})
            parts.append("q 100 0 0 100 50 100 cm /Im1 Do Q")
        for offset, line in enumerate(lines):
            parts.append(f"BT /F1 16 Tf 50 {200-offset*40} Td ({line}) Tj ET")
        page[NameObject("/Resources")] = resources
        content = DecodedStreamObject()
        content.set_data("\n".join(parts).encode())
        page[NameObject("/Contents")] = content
        stream = BytesIO()
        writer.write(stream)
        return stream.getvalue()

    def check(self, data, status, **spec):
        result = pdf.inspect_bytes(data, spec)
        self.assertEqual(result["status"], status, result)
        return result["observed"]

    def test_crop_box_rotation_and_user_unit_dimensions(self):
        crop_spec = dict(type="pdf_size", width_mm=210, height_mm=297)
        cropped = self.page_data(420, 594, crop_mm=(10, 20, 220, 317))
        self.check(cropped, "PASS", **crop_spec)
        rotated = self.page_data(210, 297, rotation=90)
        landscape = dict(type="pdf_size", width_mm=297, height_mm=210, orientation="landscape")
        self.check(rotated, "PASS", **landscape)
        portrait_observed = self.check(
            rotated, "FAIL", type="pdf_size", width_mm=297,
            height_mm=210, orientation="portrait")
        self.assertEqual(portrait_observed["mismatched_pages"], [1])
        self.check(self.page_data(210, 297, rotation=180), "PASS", **crop_spec)
        self.check(self.page_data(210, 297, rotation=270),
                   "PASS", type="pdf_size", width_mm=297, height_mm=210)
        scaled = self.page_data(105, 148.5, user_unit=2)
        self.check(scaled, "PASS", **crop_spec)

    def test_scanned_page_with_only_page_number_is_ambiguous(self):
        scanned = self.content_page(["1"], with_image=True)
        observed = self.check(scanned, "UNKNOWN", type="pdf_heading", heading="Introduction")
        self.assertEqual(observed["uncertain_pages"], [1])
        self.check(self.content_page(["Page 2 of 9"], with_image=True),
                   "UNKNOWN", type="pdf_heading", heading="Introduction")
        self.check(self.content_page(["Cover sheet"], with_image=True),
                   "FAIL", type="pdf_heading", heading="Introduction")
        self.check(self.content_page(["Introduction"]),
                   "PASS", type="pdf_heading", heading="Introduction")
        self.check(scanned, "PASS", type="pdf_pages", max_pages=1)

    def test_absent_text_encrypted_and_damaged(self):
        self.check(self.content_page([]), "UNKNOWN", type="pdf_heading", heading="Introduction")
        writer = pypdf.PdfWriter()
        writer.add_blank_page(width=595, height=842)
        writer.encrypt("secret")
        stream = BytesIO()
        writer.write(stream)
        self.check(stream.getvalue(), "UNKNOWN", type="pdf_pages", max_pages=1)
        self.check(b"invalid", "UNKNOWN", type="pdf_pages", max_pages=1)


if __name__ == "__main__":
    unittest.main()
