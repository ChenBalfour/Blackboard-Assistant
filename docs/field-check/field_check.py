#!/usr/bin/env python3
"""Field check: run the packaged review_project.py on this repository (Issue #18).

Run from the repository root:

    python -B docs/field-check/field_check.py

The script packages the current worktree (files listed by git, ignoring
ignored outputs) into a test ZIP, runs
skills/blackboard-assistant/scripts/review_project.py against
docs/field-check/manifest.json for the intact snapshot, for a copy with two
required files removed (a clearly simulated deletion, not a teacher's
revision) and for the intact snapshot again. It repeats the baseline and
records a baseline snapshot in a temporary history directory to check
stability, and compares input file hashes before and after. Actual JSON and
Markdown reports are written to docs/field-check/reports/.

The ZIP is only a carrier for the read-only checker. The course does not
require the A9 repository to be submitted as a ZIP.
"""

import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = HERE / "manifest.json"
REVIEW = ROOT / "skills" / "blackboard-assistant" / "scripts" / "review_project.py"
REPORTS = HERE / "reports"
ZIP_TIME = (2026, 1, 1, 0, 0, 0)
SIMULATED_REMOVAL = ("skills/blackboard-assistant/SKILL.md",
                     "experiments/results/exp-001/README.md")


def repo_files():
    result = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others",
         "--exclude-standard"],
        capture_output=True, timeout=60)
    if result.returncode != 0:
        raise SystemExit("git ls-files failed: " + result.stderr.decode("utf-8", "replace"))
    return sorted(name for name in result.stdout.decode("utf-8").split("\0")
                  if name and (ROOT / name).is_file())


def build_zip(destination, files, skip=()):
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in files:
            if name in skip or name.startswith("docs/field-check/reports/"):
                continue
            info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (ROOT / name).read_bytes())
    return destination


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_cli(target, fmt="json", history=None, record=False):
    command = [sys.executable, "-B", str(REVIEW), "--manifest", str(MANIFEST),
               "--target", str(target), "--format", fmt]
    if history is not None:
        command += ["--history", str(history)]
    if record:
        command += ["--record"]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=180)
    if result.returncode == 2:
        raise SystemExit("review_project.py rejected the input: " + result.stderr.strip())
    return result


def json_payload(result):
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        raise SystemExit("review_project.py did not return JSON: "
                         + result.stdout[:300] + result.stderr[:300])


def main():
    files = repo_files()
    reports = REPORTS
    reports.mkdir(exist_ok=True)
    watched = [ROOT / "README.md", ROOT / "requirements.txt",
               ROOT / "skills" / "blackboard-assistant" / "SKILL.md",
               ROOT / "experiments" / "results" / "exp-001" / "README.md",
               MANIFEST]
    before = {str(path.relative_to(ROOT)): sha256(path) for path in watched
              if path.exists()}

    with tempfile.TemporaryDirectory(prefix="dm-field-check-") as scratch:
        space = Path(scratch)
        intact = build_zip(space / "project.zip", files)
        intact_again = build_zip(space / "project-again.zip", files)
        removed = build_zip(space / "project-missing.zip", files,
                            skip=SIMULATED_REMOVAL)
        intact_hash, again_hash = sha256(intact), sha256(intact_again)
        history = space / "history"

        baseline = run_cli(intact)
        (reports / "baseline.json").write_text(baseline.stdout, encoding="utf-8", newline="\n")
        (reports / "baseline.md").write_text(
            run_cli(intact, fmt="markdown").stdout, encoding="utf-8", newline="\n")
        missing = run_cli(removed)
        (reports / "missing.json").write_text(missing.stdout, encoding="utf-8", newline="\n")
        (reports / "missing.md").write_text(
            run_cli(removed, fmt="markdown").stdout, encoding="utf-8", newline="\n")
        restored = run_cli(intact)
        (reports / "restored.json").write_text(restored.stdout, encoding="utf-8", newline="\n")

        first = run_cli(intact, history=history, record=True)
        (reports / "history-first.json").write_text(first.stdout, encoding="utf-8", newline="\n")
        second = run_cli(intact, history=history, record=True)
        (reports / "history-second.json").write_text(second.stdout, encoding="utf-8", newline="\n")

    baseline_json, missing_json, restored_json = (
        json_payload(item) for item in (baseline, missing, restored))
    first_json, second_json = json_payload(first), json_payload(second)
    summary = baseline_json["summary"]
    blocking = missing_json["summary"]["blocking_failures"]
    problems = []
    if baseline.returncode != 0 or summary["verdict"] != "pass":
        problems.append(f"intact snapshot should pass, got {summary['verdict']}")
    if len(baseline_json["rules"]) != 13 or any(
            row["status"] != "PASS" for row in baseline_json["rules"]):
        problems.append("intact snapshot should have 13 PASS rules")
    if missing.returncode != 1 or missing_json["summary"]["verdict"] != "fail":
        problems.append(f"missing-file snapshot should fail, got {missing_json['summary']['verdict']}")
    if blocking != ["skill-md", "three-condition-table"]:
        problems.append(f"unexpected blocking failures: {blocking}")
    if [row.get("missing_entry") for row in missing_json["rules"]
            if row["rule_id"] in blocking] != ["skills/blackboard-assistant/SKILL.md",
                                               "experiments/results/exp-001/README.md"]:
        problems.append("blocking rows should name the removed paths")
    if restored.returncode != 0 or restored_json != baseline_json:
        problems.append("restored snapshot should match the baseline JSON exactly")
    if first.returncode != 0 or first_json["history_status"] != "recorded":
        problems.append("first history write should be recorded")
    if second.returncode != 0 or second_json["history_status"] != "unchanged" \
            or second_json["recorded_snapshot"] != first_json["recorded_snapshot"]:
        problems.append("repeated history write should be unchanged")
    if intact_hash != again_hash:
        problems.append("rebuilt ZIP hash is not stable")
    if baseline_json["target_sha256"] != restored_json["target_sha256"]:
        problems.append("target digest changed across runs")
    if missing_json["target_sha256"] == baseline_json["target_sha256"]:
        problems.append("missing-file snapshot unexpectedly has the intact digest")
    after = {str(path.relative_to(ROOT)): sha256(path) for path in watched if path.exists()}
    changed = [name for name in before if before[name] != after.get(name)]
    if changed:
        problems.append("input files changed: " + ", ".join(changed))

    print("Field check (Issue #18) - Blackboard Assistant repository snapshot")
    print("Test carrier: a test ZIP of the worktree; the course does not require a ZIP for the A9 repository.")
    print(f"Manifest: docs/field-check/manifest.json ({len(baseline_json['rules'])} rules; "
          "sources: guide page 5 checklist, guide page 16 brief A9, website Track A A9)")
    print(f"[1] intact snapshot: {summary['verdict']} "
          f"({summary['passed_required']}/{summary['applicable_required']} required rules pass)")
    print(f"[2] simulated deletion of {SIMULATED_REMOVAL[0]} and {SIMULATED_REMOVAL[1]}: "
          f"{missing_json['summary']['verdict']} (blocking: {', '.join(blocking)})")
    print(f"[3] restored snapshot: {restored_json['summary']['verdict']}; "
          "JSON equals the first run exactly")
    print(f"[4] repeated history write: {second_json['history_status']}; "
          f"snapshot {first_json['recorded_snapshot'][:12]}; "
          f"target sha256 {baseline_json['target_sha256'][:12]}")
    print(f"Input files unchanged: {len(before)}/{len(before)} SHA-256 identical; "
          f"rebuilt ZIP hash stable ({intact_hash[:12]})")
    print("Reports: docs/field-check/reports/baseline.{json,md}, missing.{json,md}, "
          "restored.json, history-{first,second}.json")
    print("Not machine-checkable here (manual review in docs/field-check/README.md): README content, "
          "model versions, 'when not to use it' text, the 20-40 prompt count, blinding.")
    if problems:
        print("UNEXPECTED RESULT:")
        for problem in problems:
            print("  -", problem)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
