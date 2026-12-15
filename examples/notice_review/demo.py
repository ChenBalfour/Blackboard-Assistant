"""Run an offline school or simulated client change review. Files live in a temporary folder."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills/blackboard-assistant/scripts"))
from extract_brief import extract
from review_project import review
from project_report import format_report


def build(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name in files:
            z.writestr(name, b"synthetic fixture")


def replay(client=False, verbose=False):
    label, key, group, exempt = ("Client", "batch", "EU", "US") if client else ("Course", "section", "B", "A")
    main = "summary.pdf" if client else "report.pdf"
    added = "exports/metrics.csv" if client else "predictions.csv"
    cap = key.title() + " " + group + " only: "
    brief = "Posted: 2026-12-01 09:00+08:00\nRequired at the ZIP root: `" + main + "`.\n"
    notice = "Effective: 2026-12-05 12:00+08:00\n" + cap + "Due: 2026-12-17 17:00+08:00\n"
    placement = "inside the ZIP" if client else "at the ZIP root"
    notice += cap + "Required " + placement + ": `" + added + "`.\nRecommended at the ZIP root: `notes.txt`.\n"
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        sources = [folder/"brief.txt", folder/"notice.txt"]
        for src, content in zip(sources, [brief, notice]):
            src.write_text(content, encoding="utf8")
        before, after = folder/"release.zip", folder/"fixed.zip"
        build(before, [main, Path(added).name] if client else [main])
        build(after, [main, added])
        if not client:
            (folder/added).write_bytes(b"local")
        manifest = folder/"manifest.json"
        def run(name, files, target, scope, expected):
            doc = extract(label, "Demo", files, base=folder)
            manifest.write_text(json.dumps(doc), encoding="utf8")
            out = review(manifest, target, scope, folder, folder/"history", record=True)
            verdict = out["summary"]["verdict"]
            print(f"{label:6} {name:10} {verdict:8} {out['history_status']}")
            if verbose:
                print(format_report(out))
            if verdict != expected:
                raise AssertionError((name, out))
            return out
        selected = {key: group}
        run("baseline", sources[:1], before, selected, "pass")
        changed = run("amended", sources, before, selected, "fail")
        if client:
            assert changed["rules"][1]["other_locations"] == ["metrics.csv"]
        else:
            assert changed["rules"][1]["in_workdir"]
        run("exempt", sources, before, {key: exempt}, "pass")
        run("unscoped", sources, before, {}, "unknown")
        fixed = run("repaired", sources, after, selected, "pass")
        assert fixed["recorded_snapshot"] == changed["recorded_snapshot"]
        assert fixed["summary"]["advisory"] == ["all/notes.txt"]
        return changed, fixed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for case in (False, True):
        replay(case, "--verbose" in sys.argv)
