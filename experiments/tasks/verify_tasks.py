"""QA step 3a: run check_delivery.py against every checker_smoke expectation.

For each answers/<id>.json that carries checker_smoke entries, this script
rebuilds a machine rule list from the entries (id, strength "required",
evidence {"source_id": "smoke"}, check {type, path}), runs
skills/delivermate/scripts/check_delivery.py against the planted artifact
(--target <taskdir>/<target>, --scope per entry, --workdir <taskdir>/work for
file_exists), and asserts:

  * every per-rule status equals the expected status, and
  * the summary verdict equals the task's final_verdict.

Prints one line per task and exits non-zero on the first mismatch.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent          # experiments/tasks
ANSWERS = HERE / "answers"
REPO_ROOT = HERE.parent.parent
CHECKER = REPO_ROOT / "skills" / "delivermate" / "scripts" / "check_delivery.py"


def task_dir(task_id):
    for root in ("dev", "heldout"):
        candidate = HERE / root / task_id
        if (candidate / "meta.json").exists():
            return candidate
    raise SystemExit(f"task dir not found for {task_id}")


def run_smoke(answer):
    task_id = answer["task_id"]
    entries = answer.get("checker_smoke") or []
    if not entries:
        print(f"{task_id}: no checker_smoke entries, skipped")
        return
    scopes = [e.get("scope") for e in entries]
    if any(s is None for s in scopes) or any(s != scopes[0] for s in scopes):
        raise SystemExit(f"{task_id}: checker_smoke entries must share one scope")
    scope = scopes[0] or {}
    rules = [
        {
            "id": f"smoke-{i}",
            "strength": "required",
            "evidence": {"source_id": "smoke"},
            "check": {"type": e["type"], "path": e["path"]},
        }
        for i, e in enumerate(entries)
    ]
    tdir = task_dir(task_id)
    target = tdir / answer["target"]
    command = [sys.executable, "-B", str(CHECKER), "--target", str(target)]
    if scope:
        for key, value in scope.items():
            command += ["--scope", f"{key}={value}"]
    if any(e["type"] == "file_exists" for e in entries):
        command += ["--workdir", str(tdir / "work")]
    with tempfile.TemporaryDirectory() as scratch:
        rules_path = Path(scratch) / "rules.json"
        rules_path.write_text(json.dumps(rules), encoding="utf-8")
        command = ([sys.executable, "-B", str(CHECKER), "--rules", str(rules_path),
                    "--target", str(target)])
        if scope:
            for key, value in scope.items():
                command += ["--scope", f"{key}={value}"]
        if any(e["type"] == "file_exists" for e in entries):
            command += ["--workdir", str(tdir / "work")]
        result = subprocess.run(command, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=60)
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise SystemExit(
            f"{task_id}: checker output is not JSON (exit {result.returncode}): "
            f"stdout={result.stdout[:300]!r} stderr={result.stderr[:300]!r}")
    if payload.get("status") == "error":
        raise SystemExit(f"{task_id}: checker error: {payload.get('reason')}")
    results = payload["rules"]
    failures = []
    for i, entry in enumerate(entries):
        got = results[i]["status"]
        if got != entry["status"]:
            failures.append(
                f"rule {i} ({entry['type']} {entry['path']}): "
                f"expected {entry['status']}, got {got}")
    verdict = payload["summary"]["verdict"]
    if verdict != answer["final_verdict"]:
        failures.append(
            f"summary verdict: expected {answer['final_verdict']}, got {verdict}")
    if failures:
        raise SystemExit(f"{task_id}: smoke mismatch: {'; '.join(failures)}")
    print(f"{task_id}: {len(entries)} smoke check(s) OK (verdict {verdict})")


def main():
    answer_files = sorted(ANSWERS.glob("*.json"))
    if not answer_files:
        raise SystemExit("no answer keys found")
    for path in answer_files:
        run_smoke(json.loads(path.read_text(encoding="utf-8")))
    print(f"verify_tasks: {len(answer_files)} answer keys checked, all OK")


if __name__ == "__main__":
    main()
