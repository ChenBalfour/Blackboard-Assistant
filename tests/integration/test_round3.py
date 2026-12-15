"""Independent offline adversarial QA for the packaged Blackboard Assistant V3 skill.

Only standard-library unittest plus an optional pypdf dependency are used.
Every test acts on synthetic files in temporary folders and imports the
standalone skill scripts through sys.path.  No test invokes an external
command, a network service, a model, or a real user file.
"""

from io import BytesIO
import hashlib
import json
import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch

WORKSPACE = Path(__file__).resolve().parents[2]
SKILL = WORKSPACE / "skills" / "blackboard-assistant"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

import check_delivery as delivery
import check_update as update
import inspect_notebook as notebook
import inspect_pdf as pdf
import project_report as report
import review_project as review
import rule_history
import save_attachment
import sync_attachment

try:
    import pypdf
except ImportError:  # optional dependency
    pypdf = None


def notebook_bytes(cells, nbformat=4, minor=5):
    return json.dumps(
        dict(nbformat=nbformat, nbformat_minor=minor, metadata={}, cells=cells)
    ).encode("utf-8")


def simple_rule(rule_id, path, quote="Submit the file.", strength="required", **extra):
    rule = {
        "id": rule_id,
        "revision": 1,
        "deliverable": "submission",
        "strength": strength,
        "evidence": {"source_id": "brief", "quote": quote},
        "check": {"type": "zip_entry", "path": path},
    }
    rule.update(extra)
    return rule


class Round3Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def make_zip(self, entries, name="submission.zip"):
        target = self.root / name
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(target, "w") as archive:
                for entry in entries:
                    if isinstance(entry, tuple):
                        entry_name, data = entry
                    else:
                        entry_name, data = entry, b"synthetic\n"
                    if isinstance(data, str):
                        data = data.encode("utf-8")
                    archive.writestr(entry_name, data)
        return target

    def write_json(self, name, payload):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return path

    def write_text(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def manifest(self, rules, source_text, source_name="brief.txt", **extra):
        self.write_text(source_name, source_text)
        doc = {
            "schema": 1,
            "course": "QA Course",
            "assignment": "A1",
            "sources": {"brief": source_name},
            "rules": rules,
        }
        doc.update(extra)
        return self.write_json("rules.json", doc)


class ZipAmbiguityAndPathTests(Round3Base):
    def test_zip_root_requirement_not_satisfied_by_nested_or_workdir_copy(self):
        target = self.make_zip(["sub/report.pdf", "notes.txt"])
        workdir = self.root / "work"
        workdir.mkdir()
        (workdir / "report.pdf").write_bytes(b"local copy")
        rule = {
            "id": "report",
            "revision": 1,
            "strength": "required",
            "check": {"type": "zip_entry", "path": "report.pdf"},
        }
        direct = delivery.evaluate_rule(rule, {}, target, workdir)
        self.assertEqual(direct["status"], "FAIL")
        self.assertEqual(direct["missing_entry"], "report.pdf")

        rules_path = self.write_json("rules.json", [rule])
        reviewed = update.review(None, rules_path, target, {}, workdir)
        row = reviewed["rules"][0]
        self.assertEqual(row["status"], "FAIL")
        self.assertEqual(row["missing_entry"], "report.pdf")
        self.assertIn("sub/report.pdf", row["other_locations"])
        self.assertTrue(row.get("in_workdir"))
        self.assertEqual(reviewed["summary"]["verdict"], "fail")

    def test_duplicate_exact_zip_members_make_content_check_unknown(self):
        good = notebook_bytes([
            dict(id="scores", cell_type="code", metadata={"tags": ["metrics"]},
                 source="print(1)", outputs=[])
        ])
        target = self.make_zip([
            ("analysis.ipynb", good),
            ("analysis.ipynb", b"{}"),
        ])
        rule = {
            "id": "metrics",
            "revision": 1,
            "deliverable": "submission",
            "strength": "required",
            "evidence": {"source_id": "brief", "quote": "Submit analysis.ipynb."},
            "check": {"type": "notebook_cell", "path": "analysis.ipynb", "tag": "metrics"},
        }
        manifest = self.manifest([rule], "Submit analysis.ipynb.\n")
        before = hashlib.sha256(target.read_bytes()).hexdigest()
        result = review.review(manifest, target, {}, self.root)
        self.assertEqual(result["rules"][0]["status"], "UNKNOWN")
        self.assertIn("unique", result["rules"][0]["reason"])
        self.assertEqual(result["summary"]["verdict"], "unknown")
        self.assertEqual(before, hashlib.sha256(target.read_bytes()).hexdigest())

    def test_dot_prefix_duplicate_zip_members_make_content_check_unknown(self):
        good = notebook_bytes([
            dict(id="scores", cell_type="code", metadata={"tags": ["metrics"]},
                 source="print(1)", outputs=[])
        ])
        target = self.make_zip([
            ("analysis.ipynb", good),
            ("./analysis.ipynb", good),
        ])
        self.write_text("analysis.ipynb", good.decode("utf-8"))
        rule = {
            "id": "metrics",
            "revision": 1,
            "deliverable": "submission",
            "strength": "required",
            "evidence": {"source_id": "brief", "quote": "Submit analysis.ipynb."},
            "check": {"type": "notebook_cell", "path": "analysis.ipynb",
                      "tag": "metrics", "in": "zip"},
        }
        manifest = self.manifest([rule], "Submit analysis.ipynb.\n")
        result = review.review(manifest, target, {}, self.root)
        self.assertEqual(result["rules"][0]["status"], "UNKNOWN")
        self.assertNotIn(result["summary"]["verdict"], ("pass", "fail"))

    def test_check_delivery_rejects_traversal_and_absolute_rule_paths(self):
        outside = self.root / "outside.csv"
        outside.write_text("secret,value\n", encoding="utf-8")
        workdir = self.root / "work"
        workdir.mkdir()
        candidates = [
            ("file_exists", "../outside.csv"),
            ("file_exists", str(outside)),
            ("zip_entry", "../outside.csv"),
            ("zip_entry", "/outside.csv"),
        ]
        for check_type, path in candidates:
            with self.subTest(check_type=check_type, path=path):
                rules_path = self.write_json("rules.json", [{
                    "id": "escape",
                    "strength": "required",
                    "check": {"type": check_type, "path": path},
                }])
                with self.assertRaises(ValueError):
                    delivery.load_rules(rules_path)

    def test_check_delivery_rejects_duplicate_rule_ids(self):
        rules_path = self.write_json("rules.json", [
            {"id": "dup", "strength": "required",
             "check": {"type": "zip_entry", "path": "a.pdf"}},
            {"id": "dup", "strength": "required",
             "check": {"type": "zip_entry", "path": "b.pdf"}},
        ])
        with self.assertRaises(ValueError):
            delivery.load_rules(rules_path)


class ScopeAndContradictionTests(Round3Base):
    def test_scope_condition_definite_exclusion_beats_missing_other_key(self):
        target = self.make_zip(["other.txt"])
        rule = {
            "id": "co.forecast",
            "strength": "required",
            "applies_if": {"section": "B", "batch": "formal"},
            "check": {"type": "zip_entry", "path": "forecast.csv"},
        }
        self.assertEqual(
            delivery.evaluate_rule(rule, {"section": "A"}, target, self.root)["status"],
            "N/A",
        )
        missing_batch = delivery.evaluate_rule(rule, {"section": "B"}, target, self.root)
        self.assertEqual(missing_batch["status"], "UNKNOWN")
        self.assertIn("batch", missing_batch["detail"])
        missing_all = delivery.evaluate_rule(rule, {}, target, self.root)
        self.assertEqual(missing_all["status"], "UNKNOWN")
        self.assertIn("section", missing_all["detail"])
        self.assertIn("batch", missing_all["detail"])
        matches = delivery.evaluate_rule(
            rule, {"section": "B", "batch": "formal"}, target, self.root
        )
        self.assertEqual(matches["status"], "FAIL")
        excluded = delivery.evaluate_rule(
            rule, {"section": "B", "batch": "pilot"}, target, self.root
        )
        self.assertEqual(excluded["status"], "N/A")

    def test_delivery_parse_scope_rejects_duplicate_conflicting_keys(self):
        with self.assertRaises(ValueError):
            delivery.parse_scope(["section=A", "section=B"])

    def test_check_update_rejects_modified_rule_without_revision_increment(self):
        target = self.make_zip(["a.pdf", "b.pdf"])
        previous = self.write_json("previous.json", [
            {"id": "report", "revision": 1, "strength": "required",
             "check": {"type": "zip_entry", "path": "a.pdf"}}
        ])
        current = self.write_json("current.json", [
            {"id": "report", "revision": 1, "strength": "required",
             "check": {"type": "zip_entry", "path": "b.pdf"}}
        ])
        with self.assertRaises(ValueError):
            update.review(previous, current, target, {})

    def test_check_update_conflict_evidence_prevents_pass(self):
        target = self.make_zip(["report.pdf"])
        rules = self.write_json("rules.json", [{
            "id": "report",
            "revision": 1,
            "strength": "required",
            "evidence": {"source_id": "brief", "quote": "Submit report.pdf."},
            "conflict": {"source_id": "notice", "quote": "Use new.pdf instead."},
            "check": {"type": "zip_entry", "path": "report.pdf"},
        }])
        result = update.review(None, rules, target, {})
        row = result["rules"][0]
        self.assertEqual(row["status"], "UNKNOWN")
        self.assertEqual(result["summary"]["verdict"], "unknown")
        self.assertNotIn("report", result["summary"].get("blocking_failures", []))

    def test_check_update_reports_confirmed_failure_with_omitted_rule(self):
        target = self.make_zip(["other.txt"])
        previous = self.write_json("previous.json", [
            {"id": "a", "revision": 1, "strength": "required",
             "check": {"type": "zip_entry", "path": "a.pdf"}},
            {"id": "b", "revision": 1, "strength": "required",
             "check": {"type": "zip_entry", "path": "b.pdf"}},
        ])
        current = self.write_json("current.json", [
            {"id": "a", "revision": 1, "strength": "required",
             "check": {"type": "zip_entry", "path": "a.pdf"}},
        ])
        missing = update.review(previous, current, target, {})
        self.assertEqual(missing["omitted_rules_to_confirm"], ["b"])
        self.assertEqual(missing["summary"]["verdict"], "fail")
        self.assertEqual(missing["summary"]["blocking_failures"], ["a"])

        target = self.make_zip(["a.pdf"])
        fixed_one = update.review(previous, current, target, {})
        self.assertEqual(fixed_one["summary"]["verdict"], "unknown")
        self.assertEqual(fixed_one["summary"]["blocking_failures"], [])
        self.assertEqual(fixed_one["omitted_rules_to_confirm"], ["b"])


class HistoryAndEvidenceTests(Round3Base):
    def test_review_project_omitted_prior_rule_holds_history_and_unknown(self):
        target = self.make_zip(["a.pdf", "b.pdf"])
        source = "Submit a.pdf.\nSubmit b.pdf.\n"
        both = [
            simple_rule("a", "a.pdf", "Submit a.pdf."),
            simple_rule("b", "b.pdf", "Submit b.pdf."),
        ]
        manifest = self.manifest(both, source)
        history = self.root / "history"
        first = review.review(manifest, target, {}, self.root, history, record=True)
        self.assertEqual(first["summary"]["verdict"], "pass")
        baseline = first["recorded_snapshot"]
        self.assertIsNotNone(baseline)

        self.manifest([both[0]], source)
        omitted = review.review(manifest, target, {}, self.root, history, record=True)
        row = next(item for item in omitted["rules"] if item["rule_id"] == "b")
        self.assertEqual(row["change"], "omitted")
        self.assertEqual(row["status"], "UNKNOWN")
        self.assertEqual(omitted["summary"]["verdict"], "unknown")
        self.assertEqual(omitted["history_status"], "held_for_review")
        self.assertIsNone(omitted["recorded_snapshot"])
        self.assertEqual(omitted["previous_snapshot"], baseline)

        repeated = review.review(manifest, target, {}, self.root, history, record=True)
        self.assertEqual(repeated["previous_snapshot"], baseline)
        self.assertIsNone(repeated["recorded_snapshot"])
        self.assertEqual(repeated["history_status"], "held_for_review")

    def test_review_project_rejects_partial_and_unknown_withdrawal(self):
        target = self.make_zip(["a.pdf"])
        source = "Submit a.pdf.\nSection A may withdraw it.\n"
        manifest = self.manifest(
            [simple_rule("a", "a.pdf", "Submit a.pdf.",
                         applies_if={"section": "A"})],
            source,
        )
        history = self.root / "history"
        baseline = review.review(manifest, target, {"section": "A"},
                                 self.root, history, record=True)["recorded_snapshot"]

        # A partial withdrawal must not be expressed by adding applies_if.
        self.manifest(
            [],
            source,
            withdrawn=[{
                "id": "a",
                "applies_if": {"section": "A"},
                "evidence": {"source_id": "brief",
                             "quote": "Section A may withdraw it."},
            }],
        )
        with self.assertRaises(ValueError):
            review.review(manifest, target, {"section": "A"},
                          self.root, history, record=True)

        # A withdrawal for an obligation that never existed is also invalid.
        self.manifest(
            [],
            source,
            withdrawn=[{
                "id": "ghost",
                "evidence": {"source_id": "brief",
                             "quote": "Section A may withdraw it."},
            }],
        )
        with self.assertRaises(ValueError):
            review.review(manifest, target, {"section": "A"},
                          self.root, history, record=True)

        # The verified head must remain untouched after both rejected attempts.
        heads = list(history.rglob("HEAD"))
        self.assertTrue(heads)
        self.assertEqual(heads[0].read_text("ascii").strip(), baseline)

    def test_review_project_corrupted_source_object_blocks_history_read(self):
        target = self.make_zip(["a.pdf"])
        manifest = self.manifest([simple_rule("a", "a.pdf", "Submit a.pdf.")],
                                 "Submit a.pdf.\n")
        history = self.root / "history"
        saved = review.review(manifest, target, {}, self.root, history, record=True)
        snapshot_sha = saved["recorded_snapshot"]
        doc, _ = rule_history.evidence_bundle(manifest)
        store = rule_history.History(history, doc, {})
        snapshot = json.loads((store.objects / snapshot_sha).read_text("utf-8"))
        source_hash = next(iter(snapshot["document"]["sources"].values()))
        (store.objects / source_hash).write_bytes(b"corrupt source snapshot")
        with self.assertRaises(ValueError):
            review.review(manifest, target, {}, self.root, history, record=True)
        self.assertEqual(store.head.read_text("ascii").strip(), snapshot_sha)

    def test_history_rule_reordering_keeps_history_idempotent(self):
        target = self.make_zip(["a.pdf", "b.pdf"])
        source = "Submit a.pdf.\nSubmit b.pdf.\n"
        rules = [
            simple_rule("a", "a.pdf", "Submit a.pdf."),
            simple_rule("b", "b.pdf", "Submit b.pdf."),
        ]
        manifest = self.manifest(rules, source)
        history = self.root / "history"
        first = review.review(manifest, target, {}, self.root, history, record=True)
        baseline = first["recorded_snapshot"]
        self.manifest(list(reversed(rules)), source)
        second = review.review(manifest, target, {}, self.root, history, record=True)
        self.assertEqual(second["previous_snapshot"], baseline)
        self.assertEqual(second["history_status"], "unchanged")
        self.assertEqual(second["recorded_snapshot"], baseline)

    def test_evidence_bundle_source_boundaries_and_ambiguous_quote(self):
        project = self.root / "project"
        project.mkdir()
        (self.root / "outside.md").write_text("Submit a.pdf.\n", encoding="utf-8")
        rule = simple_rule("a", "a.pdf", "Submit a.pdf.")

        def manifest_for(source_path, line=None):
            evidence = {"source_id": "brief", "quote": "Submit a.pdf."}
            if line is not None:
                evidence["line"] = line
            rule["evidence"] = evidence
            path = project / "rules.json"
            path.write_text(json.dumps({
                "schema": 1, "course": "QA", "assignment": "A1",
                "sources": {"brief": source_path}, "rules": [rule],
            }, ensure_ascii=False), encoding="utf-8")
            return path

        manifest = manifest_for("../outside.md")
        with self.assertRaises(ValueError):
            rule_history.evidence_bundle(manifest)

        (project / "brief.json").write_text('{"note": "Submit a.pdf."}\n',
                                            encoding="utf-8")
        manifest = manifest_for("brief.json")
        with self.assertRaises(ValueError):
            rule_history.evidence_bundle(manifest)

        (project / "brief.md").write_text(
            "Submit a.pdf.\nSubmit a.pdf.\n", encoding="utf-8"
        )
        manifest = manifest_for("brief.md")
        with self.assertRaises(ValueError):
            rule_history.evidence_bundle(manifest)

        manifest = manifest_for("brief.md", line=2)
        doc, raw = rule_history.evidence_bundle(manifest)
        self.assertEqual(doc["rules"][0]["evidence"]["line"], 2)
        self.assertIn("brief", raw)
        self.assertEqual(doc["rules"][0]["evidence"]["sha256"],
                         hashlib.sha256(raw["brief"]).hexdigest())

class MissingDependencyAndDocumentSafetyTests(Round3Base):
    def test_missing_pypdf_dependency_is_unknown_not_fail_or_pass(self):
        target = self.make_zip([("report.pdf", b"%PDF-1.4\nsynthetic\n%%EOF\n")])
        rule = {
            "id": "pages",
            "revision": 1,
            "deliverable": "submission",
            "strength": "required",
            "evidence": {"source_id": "brief", "quote": "Submit report.pdf."},
            "check": {"type": "pdf_pages", "path": "report.pdf", "max_pages": 1},
        }
        manifest = self.manifest([rule], "Submit report.pdf.\n")
        with patch.dict(sys.modules, {"pypdf": None}):
            result = review.review(manifest, target, {}, self.root)
        row = result["rules"][0]
        self.assertEqual(row["status"], "UNKNOWN")
        self.assertIn("pypdf", row["reason"].lower())
        self.assertEqual(result["summary"]["verdict"], "unknown")

    def test_notebook_error_and_whitespace_outputs_fail_required_output(self):
        cells = [
            dict(id="run", cell_type="code", metadata={"tags": ["chart"]},
                 source="print(1)", outputs=[
                     {"output_type": "error", "ename": "E", "evalue": "boom",
                      "traceback": ["boom"]},
                     {"output_type": "display_data",
                      "data": {"text/plain": "   \n"}},
                 ]),
            dict(id="notes", cell_type="markdown", metadata={"tags": ["chart"]},
                 source="# Chart notes\n", outputs=[]),
        ]
        raw = notebook_bytes(cells)
        ambiguous = notebook.inspect_bytes(
            raw, {"type": "notebook_cell", "tag": "chart", "require_output": True}
        )
        self.assertEqual(ambiguous["status"], "UNKNOWN")
        # A tag shared by two cells cannot establish which output is required.
        require = notebook.inspect_bytes(
            raw, {"type": "notebook_cell", "cell_id": "run", "require_output": True}
        )
        self.assertEqual(require["status"], "FAIL")
        forbid = notebook.inspect_bytes(
            raw, {"type": "notebook_cell", "cell_id": "run", "forbid_errors": True}
        )
        self.assertEqual(forbid["status"], "FAIL")
        markdown = notebook.inspect_bytes(
            raw, {"type": "notebook_cell", "cell_id": "notes",
                  "require_output": True}
        )
        self.assertEqual(markdown["status"], "UNKNOWN")

    def test_notebook_fenced_fake_heading_ignored_and_duplicates_unknown(self):
        cells = [
            dict(id="one", cell_type="markdown", metadata={},
                 source="# Results\n\n~~~\n# Results\n~~~\n"),
        ]
        raw = notebook_bytes(cells)
        unique = notebook.inspect_bytes(raw, {"type": "notebook_cell",
                                             "heading": "Results"})
        self.assertEqual(unique["status"], "PASS")
        self.assertEqual(unique["observed"]["positions"], [1])

        cells.append(dict(id="two", cell_type="markdown", metadata={},
                          source="# Results\n"))
        duplicate = notebook.inspect_bytes(
            notebook_bytes(cells),
            {"type": "notebook_cell", "heading": "Results"},
        )
        self.assertEqual(duplicate["status"], "UNKNOWN")

    def test_notebook_invalid_output_flag_types_are_unknown(self):
        cells = [
            dict(id="run", cell_type="code", metadata={},
                 source="print(1)",
                 outputs=[{"output_type": "stream", "text": ["ok\n"]}]),
        ]
        raw = notebook_bytes(cells)
        for flag in ({"require_output": "yes"}, {"forbid_errors": 1}):
            with self.subTest(flag=flag):
                result = notebook.inspect_bytes(
                    raw, {"type": "notebook_cell", "cell_id": "run", **flag}
                )
                self.assertEqual(result["status"], "UNKNOWN")

    def test_review_project_content_size_limit_returns_unknown(self):
        target = self.make_zip([("nb.ipynb", notebook_bytes([
            dict(id="chart", cell_type="code", metadata={"tags": ["chart"]},
                 source="print(1)", outputs=[])
        ]))])
        rule = {
            "id": "chart",
            "revision": 1,
            "deliverable": "submission",
            "strength": "required",
            "evidence": {"source_id": "brief", "quote": "Submit nb.ipynb."},
            "check": {"type": "notebook_cell", "path": "nb.ipynb", "tag": "chart"},
        }
        manifest = self.manifest([rule], "Submit nb.ipynb.\n")
        with patch.object(review, "MAX_BYTES", 64):
            result = review.review(manifest, target, {}, self.root)
        self.assertEqual(result["rules"][0]["status"], "UNKNOWN")
        self.assertIn("safely inspect", result["rules"][0]["reason"])
        self.assertEqual(result["summary"]["verdict"], "unknown")

    def test_review_project_workdir_document_requires_explicit_workdir(self):
        cells = [dict(id="chart", cell_type="code",
                      metadata={"tags": ["chart"]}, source="print(1)",
                      outputs=[])]
        raw = notebook_bytes(cells)
        target = self.make_zip([("nb.ipynb", raw)])
        rule = {
            "id": "chart",
            "revision": 1,
            "deliverable": "submission",
            "strength": "required",
            "evidence": {"source_id": "brief", "quote": "Submit nb.ipynb."},
            "check": {"type": "notebook_cell", "path": "nb.ipynb",
                      "tag": "chart", "in": "workdir"},
        }
        manifest = self.manifest([rule], "Submit nb.ipynb.\n")
        no_workdir = review.review(manifest, target, {}, None)
        self.assertEqual(no_workdir["rules"][0]["status"], "UNKNOWN")
        self.assertIn("workdir", no_workdir["rules"][0].get("reason", "").lower())
        self.assertEqual(no_workdir["summary"]["verdict"], "unknown")

        (self.root / "nb.ipynb").write_bytes(raw)
        with_workdir = review.review(manifest, target, {}, self.root)
        self.assertEqual(with_workdir["rules"][0]["status"], "PASS")
        self.assertEqual(with_workdir["summary"]["verdict"], "pass")

    def test_save_attachment_rejects_disguised_html_and_bad_office_files(self):
        html = self.root / "download.bin"
        html.write_bytes(b"<!DOCTYPE html><html>Sign in</html>")
        bad_docx = self.root / "bad.docx"
        with zipfile.ZipFile(bad_docx, "w") as archive:
            archive.writestr("other.xml", "<other/>")
        bad_pdf = self.root / "bad.pdf"
        bad_pdf.write_bytes(b"%PDF-1.4\nsynthetic without end marker\n")
        out = self.root / "out"
        targets = [
            (html, out / "notes.txt"),
            (html, out / "notebook.ipynb"),
            (bad_docx, out / "slides.docx"),
            (bad_pdf, out / "report.pdf"),
        ]
        for source, target in targets:
            with self.subTest(target=target.name):
                with self.assertRaises(ValueError):
                    save_attachment.save(source, target)
                self.assertFalse(target.exists())
        self.assertEqual(list(out.iterdir()), [])

    def test_save_attachment_refuses_overwrite_and_reuses_identical(self):
        target = self.root / "work" / "notes.txt"
        target.parent.mkdir()
        target.write_bytes(b"teacher original\n")
        source = self.root / "download.bin"
        source.write_bytes(b"student draft\n")
        with self.assertRaises(ValueError):
            save_attachment.save(source, target)
        self.assertEqual(target.read_bytes(), b"teacher original\n")

        source.write_bytes(b"teacher original\n")
        result = save_attachment.save(source, target)
        self.assertEqual(result["status"], "reused")
        self.assertEqual(target.read_bytes(), b"teacher original\n")
        self.assertEqual(result["sha256"],
                         hashlib.sha256(b"teacher original\n").hexdigest())

    def test_sync_attachment_blocks_database_and_escape_targets(self):
        course = self.root / "course"
        course.mkdir()
        source = self.root / "download.bin"
        source.write_bytes(b"synthetic attachment\n")
        for relative in ("../outside.txt", ".bb-study.sqlite3",
                         str(self.root / "absolute.txt")):
            with self.subTest(relative=relative):
                with self.assertRaises(ValueError):
                    sync_attachment.sync(course, source, relative)
        self.assertFalse((self.root / "outside.txt").exists())
        self.assertFalse((course / ".bb-study.sqlite3").exists())
        self.assertFalse((self.root / "absolute.txt").exists())

    def test_report_escapes_untrusted_evidence_markdown(self):
        quote = ("Submit report.pdf.\n## Injected heading\n| a | b |\n"
                 "`backtick` ~~~ [link](http://example.invalid)")
        target = self.make_zip(["other.txt"])
        manifest = self.manifest([simple_rule("report", "report.pdf", quote)], quote + "\n")
        result = review.review(manifest, target, {}, self.root)
        rendered = report.format_report(result)
        self.assertFalse(any(line.startswith("## Injected heading")
                             for line in rendered.splitlines()))
        self.assertNotIn("| a | b |", rendered)
        self.assertIn("a ¦ b", rendered)
        self.assertIn("## 必须处理", rendered)


@unittest.skipUnless(pypdf, "optional pypdf dependency is unavailable")
class PdfSafetyTests(Round3Base):
    def blank_pdf(self, pages=1, encrypted=False):
        writer = pypdf.PdfWriter()
        for _ in range(pages):
            writer.add_blank_page(width=210 * 72 / 25.4, height=297 * 72 / 25.4)
        if encrypted:
            writer.encrypt("secret")
        stream = BytesIO()
        writer.write(stream)
        return stream.getvalue()

    def content_pdf(self, lines, with_image=False):
        from pypdf.generic import (DecodedStreamObject, DictionaryObject,
                                   NameObject, NumberObject)
        writer = pypdf.PdfWriter()
        page = writer.add_blank_page(width=210 * 72 / 25.4,
                                     height=297 * 72 / 25.4)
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
            parts.append(f"BT /F1 16 Tf 50 {200 - offset * 40} Td ({line}) Tj ET")
        page[NameObject("/Resources")] = resources
        content = DecodedStreamObject()
        content.set_data("\n".join(parts).encode("utf-8"))
        page[NameObject("/Contents")] = content
        stream = BytesIO()
        writer.write(stream)
        return stream.getvalue()

    def test_pdf_manual_appendix_and_invalid_limits_are_unknown(self):
        data = self.blank_pdf()
        checks = [
            dict(type="pdf_pages", max_pages=1, exclude_appendix=True),
            dict(type="pdf_pages", max_pages=1, exclude_appendix="yes"),
            dict(type="pdf_pages", max_pages=True),
            dict(type="pdf_pages", max_pages=0),
            dict(type="pdf_size", width_mm=0, height_mm=297),
            dict(type="pdf_size", width_mm=210, height_mm=297,
                 tolerance_mm=-1),
            dict(type="pdf_size", width_mm=210, height_mm=297,
                 orientation="square"),
        ]
        for spec in checks:
            with self.subTest(spec=spec):
                result = pdf.inspect_bytes(data, spec)
                self.assertEqual(result["status"], "UNKNOWN")

    def test_pdf_image_only_page_and_partial_heading_line(self):
        image_only = self.content_pdf([], with_image=True)
        result = pdf.inspect_bytes(
            image_only, dict(type="pdf_heading", heading="Introduction")
        )
        self.assertEqual(result["status"], "UNKNOWN")

        longer_line = self.content_pdf(["Introduction and Scope"])
        prefix = pdf.inspect_bytes(
            longer_line, dict(type="pdf_heading", heading="Introduction")
        )
        self.assertEqual(prefix["status"], "FAIL")

    def test_pdf_size_uses_visible_crop_intersection_and_rotation(self):
        from pypdf.generic import RectangleObject
        writer = pypdf.PdfWriter()
        page = writer.add_blank_page(width=210 * 72 / 25.4,
                                     height=297 * 72 / 25.4)
        page.cropbox = RectangleObject([
            10 * 72 / 25.4, 20 * 72 / 25.4,
            220 * 72 / 25.4, 317 * 72 / 25.4,
        ])
        stream = BytesIO()
        writer.write(stream)
        cropped = stream.getvalue()
        visible = pdf.inspect_bytes(
            cropped,
            dict(type="pdf_size", width_mm=200, height_mm=277,
                 tolerance_mm=0.2),
        )
        self.assertEqual(visible["status"], "PASS")
        full = pdf.inspect_bytes(
            cropped,
            dict(type="pdf_size", width_mm=210, height_mm=297),
        )
        self.assertEqual(full["status"], "FAIL")

        writer = pypdf.PdfWriter()
        rotated_page = writer.add_blank_page(width=210 * 72 / 25.4,
                                             height=297 * 72 / 25.4)
        rotated_page.rotate(270)
        stream = BytesIO()
        writer.write(stream)
        rotated = stream.getvalue()
        landscape = pdf.inspect_bytes(
            rotated,
            dict(type="pdf_size", width_mm=297, height_mm=210,
                 orientation="landscape"),
        )
        self.assertEqual(landscape["status"], "PASS")
        portrait = pdf.inspect_bytes(
            rotated,
            dict(type="pdf_size", width_mm=297, height_mm=210,
                 orientation="portrait"),
        )
        self.assertEqual(portrait["status"], "FAIL")


class InstallationAndInstructionsTests(unittest.TestCase):
    def test_documented_skill_resources_exist_in_standalone_tree(self):
        skill_md = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: blackboard-assistant", skill_md)
        referenced = [
            "references/blackboard.md",
            "references/project_review.md",
            "references/rules.md",
            "references/run_checker.schema.json",
            "references/initial.json",
            "references/revised.json",
            "scripts/review_project.py",
            "scripts/check_update.py",
            "scripts/sync_attachment.py",
            "scripts/save_attachment.py",
        ]
        for relative in referenced:
            with self.subTest(relative=relative):
                self.assertTrue((SKILL / relative).is_file(), relative)
        self.assertIn("scripts/review_project.py", skill_md)
        self.assertIn("scripts/check_update.py", skill_md)
        blackboard = (SKILL / "references" / "blackboard.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("scripts/sync_attachment.py", blackboard)


if __name__ == "__main__":
    unittest.main()
