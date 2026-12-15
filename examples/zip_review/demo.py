#!/usr/bin/env python3
"""Offline demo of the read-only ZIP delivery check (synthetic example).

Run from the repository root:

    python -B examples/zip_review/demo.py

The fixture includes prewritten rules for brief.md and notice.md.
This offline replay performs no live extraction. The demo builds a
temporary working folder and ZIPs from synthetic text, calls
skills/blackboard-assistant/scripts/check_delivery.py for every scenario, verifies the
checker's JSON and exit code, and writes the checker output to replay/ with
machine paths normalised to <demo>. The originals are never modified.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CHECKER = ROOT / "skills" / "blackboard-assistant" / "scripts" / "check_delivery.py"
RULES = HERE / "rules.json"

REPORT_PDF = b"%PDF-1.4\nsynthetic demo report; the checker never reads PDF content\n%%EOF\n"
PREDICTIONS_CSV = b"id,pred\n1,0.5\n2,0.2\n"
NOTES_TXT = b"personal reminder: the CSV is still only in this folder\n"

SCENARIOS = [
    {
        "name": "b_missing",
        "title": "Section B, initial ZIP",
        "scope": ["section=B"],
        "target": "submission.zip",
        "expected_exit": 1,
        "expected_verdict": "fail",
        "expected_statuses": {"a3.report": "PASS", "a3.predictions": "FAIL"},
        "expected_blocking": ["a3.predictions"],
        "expected_pending": [],
    },
    {
        "name": "a_exempt",
        "title": "Section A, initial ZIP",
        "scope": ["section=A"],
        "target": "submission.zip",
        "expected_exit": 0,
        "expected_verdict": "pass",
        "expected_statuses": {"a3.report": "PASS", "a3.predictions": "N/A"},
        "expected_blocking": [],
        "expected_pending": [],
    },
    {
        "name": "unknown_scope",
        "title": "Section unknown (no scope given), initial ZIP",
        "scope": [],
        "target": "submission.zip",
        "expected_exit": 3,
        "expected_verdict": "unknown",
        "expected_statuses": {"a3.report": "PASS", "a3.predictions": "UNKNOWN"},
        "expected_blocking": [],
        "expected_pending": ["a3.predictions"],
    },
    {
        "name": "b_fixed",
        "title": "Section B, rebuilt fixed.zip with predictions.csv at the root",
        "scope": ["section=B"],
        "target": "fixed.zip",
        "expected_exit": 0,
        "expected_verdict": "pass",
        "expected_statuses": {"a3.report": "PASS", "a3.predictions": "PASS"},
        "expected_blocking": [],
        "expected_pending": [],
    },
]


def load_rules():
    payload = json.loads(RULES.read_text(encoding="utf-8"))
    return {rule["id"]: rule for rule in payload["rules"]}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_checker(scope_pairs, target, cwd):
    command = [sys.executable, "-B", str(CHECKER), "--rules", str(RULES),
               "--target", target, "--workdir", "work"]
    for pair in scope_pairs:
        command += ["--scope", pair]
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=120)
    except OSError as error:
        return None, None, [f"could not start the checker: {error}"]
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return result.returncode, None, [
            f"checker did not return JSON (exit {result.returncode}): "
            f"{result.stderr.strip()[:300]!r}"]
    return result.returncode, payload, []


def verify(scenario, code, payload, rules_by_id):
    problems = []
    if payload is None:
        return ["checker produced no JSON"]
    if payload.get("target") != scenario["target"]:
        problems.append(f"target {payload.get('target')!r} != {scenario['target']!r}")
    summary = payload["summary"]
    if code != scenario["expected_exit"]:
        problems.append(f"exit {code} != expected {scenario['expected_exit']}")
    if summary["verdict"] != scenario["expected_verdict"]:
        problems.append(f"verdict {summary['verdict']!r} != {scenario['expected_verdict']!r}")
    statuses = {item["rule_id"]: item["status"] for item in payload["rules"]}
    if statuses != scenario["expected_statuses"]:
        problems.append(f"statuses {statuses} != {scenario['expected_statuses']}")
    if summary["blocking_failures"] != scenario["expected_blocking"]:
        problems.append(f"blocking {summary['blocking_failures']} != {scenario['expected_blocking']}")
    if summary["pending_required"] != scenario["expected_pending"]:
        problems.append(f"pending {summary['pending_required']} != {scenario['expected_pending']}")
    for item in payload["rules"]:
        rule = rules_by_id[item["rule_id"]]
        if item.get("source_id") != rule["evidence"]["source_id"]:
            problems.append(f"{item['rule_id']}: source_id {item.get('source_id')!r} lost")
        if item["status"] in ("PASS", "FAIL") and not item.get("observed_entries"):
            problems.append(f"{item['rule_id']}: observed_entries missing")
        if item["status"] == "FAIL":
            wanted = rule["check"]["path"].rstrip("/")
            if item.get("missing_entry") != wanted:
                problems.append(f"{item['rule_id']}: missing_entry {item.get('missing_entry')!r} != {wanted!r}")
            if not str(item.get("action", "")).strip():
                problems.append(f"{item['rule_id']}: action missing")
    return problems


def normalize(value, root):
    prefixes = (str(root), root.as_posix())

    def walk(item):
        if isinstance(item, str):
            for prefix in prefixes:
                item = item.replace(prefix, "<demo>")
            return item.replace("\\", "/")
        if isinstance(item, list):
            return [walk(child) for child in item]
        if isinstance(item, dict):
            return {key: walk(child) for key, child in item.items()}
        return item

    return walk(value)


def describe(item, rule, scope_pairs):
    status = item["status"]
    conditions = rule.get("applies_if") or {}
    if status == "N/A":
        shown = ", ".join(f"{key}={value}" for key, value in conditions.items())
        return f"does not apply (condition {shown})"
    if status == "UNKNOWN":
        provided = {pair.split("=", 1)[0] for pair in scope_pairs if "=" in pair}
        missing = [key for key in conditions if key not in provided]
        return "needs the scope key(s) " + (", ".join(missing) if missing else "?") + "; ask first"
    entries = item.get("observed_entries") or []
    shown = ", ".join(entries) if entries else "(empty)"
    if status == "FAIL":
        return f"missing {item.get('missing_entry', '?')}; observed entries: {shown}"
    return "observed entries: " + shown


def build_zip(path, members):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in members:
            # Fixed entry timestamps keep the demo output (and replay hashes)
            # identical between runs.
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            # Pin the host metadata and avoid zlib-dependent output.
            info.create_system = 0
            info.external_attr = 0o600 << 16
            info.compress_type = zipfile.ZIP_STORED
            archive.writestr(info, data)


def write_text(path, text):
    # Explicit LF so the replay stays byte-identical on every platform.
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "replay",
                        help="where to write the replay files (default: examples/zip_review/replay)")
    args = parser.parse_args()

    if not CHECKER.is_file():
        print(f"checker not found: {CHECKER}", file=sys.stderr)
        return 2
    rules_by_id = load_rules()

    with tempfile.TemporaryDirectory(prefix="dm-zip-review-") as scratch:
        root = Path(scratch).resolve()
        work = root / "work"
        work.mkdir()
        (work / "report.pdf").write_bytes(REPORT_PDF)
        (work / "predictions.csv").write_bytes(PREDICTIONS_CSV)
        (work / "notes.txt").write_bytes(NOTES_TXT)
        build_zip(root / "submission.zip", [("report.pdf", REPORT_PDF)])
        original_paths = [root / "submission.zip", work / "report.pdf",
                          work / "predictions.csv", work / "notes.txt"]
        before = {path.name: sha256(path) for path in original_paths}

        outcomes = []
        for scenario in SCENARIOS:
            if scenario["target"] == "fixed.zip":
                build_zip(root / "fixed.zip",
                          [("report.pdf", REPORT_PDF),
                           ("predictions.csv", (work / "predictions.csv").read_bytes())])
            code, payload, trouble = run_checker(scenario["scope"],
                                                 scenario["target"], root)
            problems = trouble or verify(scenario, code, payload, rules_by_id)
            outcomes.append((scenario, code, payload, problems))

        after = {path.name: sha256(path) for path in original_paths}
        hash_problems = [f"{name} changed during the demo"
                         for name in before if before[name] != after.get(name)]

        lines = []
        lines.append("Blackboard Assistant offline ZIP review demo")
        lines.append("This demo uses prewritten rules from brief.md and notice.md.")
        for rule_id in ("a3.report", "a3.predictions"):
            evidence = rules_by_id[rule_id]["evidence"]
            lines.append(f"  {evidence['source_id']:<10} {evidence['location']} :: {evidence['quote']}")
        lines.append("Working folder <demo>/work: " + ", ".join(sorted(p.name for p in work.iterdir())))
        with zipfile.ZipFile(root / "submission.zip") as initial:
            lines.append("Initial ZIP <demo>/submission.zip: " + ", ".join(initial.namelist()))
        lines.append("")

        for index, (scenario, code, payload, problems) in enumerate(outcomes, 1):
            lines.append(f"[{index}] {scenario['title']}")
            if payload is not None:
                for item in payload["rules"]:
                    status = item["status"]
                    rule = rules_by_id[item["rule_id"]]
                    line = (f"    {status:<7} {item['rule_id']} "
                            f"[{item.get('source_id', '?')}] "
                            f"{describe(item, rule, scenario['scope'])}")
                    lines.append(line)
                    if status == "FAIL":
                        missing = item.get("missing_entry")
                        if missing and (work / missing).is_file() and \
                                missing not in item.get("observed_entries", []):
                            lines.append(f"    note: {missing} exists in <demo>/work but not in {scenario['target']}")
                        lines.append(f"    suggestion: add {missing} at the ZIP root, rebuild the ZIP, then re-check.")
                lines.append(f"    overall: {payload['summary']['verdict']} (checker exit {code})")
            else:
                lines.append("    checker error; see the messages below")
            lines.append("")

        lines.append("Unchanged originals (first 12 hex of SHA-256): "
                     + ", ".join(f"{name} {digest[:12]}" for name, digest in before.items()))
        lines.append("Boundary: the checker proves the required paths exist; it does not read the PDF or grade content.")
        lines.append("Replay: b_missing.json, a_exempt.json, unknown_scope.json, b_fixed.json, transcript.txt")

        # Keep a known-good replay if validation failed.
        if not hash_problems and not any(row[3] for row in outcomes):
            out_dir = args.out.resolve()
            out_dir.mkdir(parents=True, exist_ok=True)
            for scenario, code, payload, problems in outcomes:
                if payload is not None:
                    write_text(out_dir / f"{scenario['name']}.json",
                               json.dumps(normalize(payload, root), ensure_ascii=False, indent=2) + "\n")
            write_text(out_dir / "transcript.txt", "\n".join(lines) + "\n")

    for line in lines:
        print(line)
    failures = [f"[{scenario['name']}] {problem}"
                for scenario, _, _, problems in outcomes for problem in problems]
    failures += hash_problems
    if failures:
        print("\nUNEXPECTED RESULT:", file=sys.stderr)
        for failure in failures:
            print(f"  {failure}", file=sys.stderr)
        return 1
    print("\nAll four scenarios matched their expected statuses, verdicts and exit codes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
