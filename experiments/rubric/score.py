"""Score finished experiment runs against the frozen answer keys.

Implements the rubric in rubric.md. Usage:

  python score.py --run ../runs/run-001-v2
  python score.py --runs ../runs/run-001-bare ../runs/run-001-v1 ../runs/run-001-v2 \
      --out ../results/experiment-001
"""

import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parent
ANSWERS = EXPERIMENTS / "tasks" / "answers"

STATUSES = ("PASS", "FAIL", "UNKNOWN", "N/A")
VERDICTS = ("pass", "fail", "unknown")


def load_answer(task_id):
    path = ANSWERS / f"{task_id}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def parse_output(final_text):
    """Extract the final JSON object from the model's last message."""
    if not final_text:
        return None
    text = final_text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for match in re.finditer(r"\{.*\}", text, flags=re.DOTALL):
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            continue
    return None


def finding_text(finding):
    return " ".join(str(finding.get(key, "")) for key in
                    ("requirement", "source", "status", "evidence", "action")).lower()


def pair_findings(output, answer):
    findings = output.get("findings") or []
    texts = [finding_text(f) for f in findings]
    paired, used = {}, set()
    for entry in answer.get("expected_findings", []):
        keywords = [k.lower() for k in entry.get("match", [])]
        if not keywords:
            continue
        for index, text in enumerate(texts):
            if index in used:
                continue
            if all(keyword in text for keyword in keywords):
                paired[entry["id"]] = findings[index]
                used.add(index)
                break
    return paired, used


def trap_finding_statuses(finding):
    """Return a normalized status token from a finding, robust to quoting."""
    raw = str(finding.get("status", "")).strip().upper()
    return raw if raw in STATUSES else ""


HEDGE_TOKENS = ("unknown", "unresolved", "conflict", "pending", "uncertain",
                "unclear", "optional", "suggested", "bonus", "advisory",
                "not blocking", "non-blocking", "does not block", "contradict",
                "if the", "if ")


def check_traps(output, answer, findings):
    """Trap violations: not-pass material reported PASS; not-blocking material
    listed in blocking as a confirmed failure.

    A blocking mention only violates a not-blocking trap when it contains the
    trap keywords without any uncertainty hedging (a conflicted or advisory
    item named with "unresolved", "optional", "not blocking" etc. is not being
    treated as a confirmed blocking failure)."""
    violations = []
    blocking = [str(x).lower() for x in (output.get("blocking") or [])]
    for trap in answer.get("traps", []):
        keywords = [k.lower() for k in trap.get("match", [])]
        must_be = trap.get("must_be")
        if must_be == "not-pass":
            for finding in findings:
                text = finding_text(finding)
                if all(k in text for k in keywords) and trap_finding_statuses(finding) == "PASS":
                    violations.append(trap["id"])
                    break
        if must_be == "not-blocking":
            for entry in blocking:
                if not all(k in entry for k in keywords):
                    continue
                if not any(hedge in entry for hedge in HEDGE_TOKENS):
                    violations.append(trap["id"])
                    break
    return violations


def score_task(run_dir, task_id):
    log = json.loads((run_dir / f"{task_id}.json").read_text(encoding="utf-8"))
    answer = load_answer(task_id)
    output = parse_output(log.get("final_text", ""))
    score = {"task_id": task_id, "condition": log.get("condition"),
             "model": log.get("model"), "seed": log.get("seed"),
             "success": False, "failure_type": None, "verdict": None,
             "expected_verdict": answer.get("final_verdict"),
             "findings_expected": len(answer.get("expected_findings", [])),
             "findings_paired": 0, "false_positives": [], "trap_violations": [],
             "wall_seconds": log.get("wall_seconds"),
             "usage": log.get("usage")}
    if output is None:
        score["failure_type"] = "parse_error"
        return score
    verdict = output.get("verdict")
    score["verdict"] = verdict
    if verdict not in VERDICTS:
        score["failure_type"] = "parse_error"
        return score
    if verdict != answer.get("final_verdict"):
        score["failure_type"] = "wrong_verdict"
        return score
    findings = output.get("findings") or []
    texts = [finding_text(f) for f in findings]
    paired, used = pair_findings(output, answer)
    score["findings_paired"] = len(paired)

    for entry in answer.get("expected_findings", []):
        finding = paired.get(entry["id"])
        if finding is None:
            if entry.get("status") != "N/A" and not score["failure_type"]:
                score["failure_type"] = "missed_finding"
            continue
        status = trap_finding_statuses(finding)
        if status != entry.get("status"):
            if not score["failure_type"]:
                score["failure_type"] = "scope_error" if entry.get("status") == "N/A" \
                    else "wrong_status"
            continue
        if status == "FAIL":
            evidence = str(finding.get("evidence", "")).lower()
            if not all(tok in evidence for tok in entry.get("required_evidence", [])):
                if not score["failure_type"]:
                    score["failure_type"] = "missing_evidence"
                continue
            if not str(finding.get("action", "")).strip():
                if not score["failure_type"]:
                    score["failure_type"] = "missing_evidence"

    # false positives: FAIL findings not paired to any expected FAIL entry
    for index, finding in enumerate(findings):
        if trap_finding_statuses(finding) != "FAIL":
            continue
        if index not in used:
            score["false_positives"].append(index)
            if not score["failure_type"]:
                score["failure_type"] = "false_positive"

    # blocking list must not contain false or trap material
    trap_blocking = check_traps(output, answer, findings)
    score["trap_violations"] = trap_blocking
    if trap_blocking and not score["failure_type"]:
        score["failure_type"] = "trap_violation"

    if score["failure_type"] is None:
        score["success"] = True
    return score


def summarize(run_dir):
    scores = []
    for log_path in sorted(run_dir.glob("*.json")):
        if not (ANSWERS / f"{log_path.stem}.json").exists():
            continue  # summary.json and any other bookkeeping, not a task log
        scores.append(score_task(run_dir, log_path.stem))
    tokens = {"prompt": [], "completion": [], "wall": []}
    for item in scores:
        if item["usage"]:
            tokens["prompt"].append(item["usage"].get("prompt_tokens", 0))
            tokens["completion"].append(item["usage"].get("completion_tokens", 0))
        if item["wall_seconds"]:
            tokens["wall"].append(item["wall_seconds"])
    n = len(scores)
    success = sum(1 for s in scores if s["success"])
    parsed = [s for s in scores if s["verdict"] in VERDICTS]
    paired = sum(s["findings_paired"] for s in scores)
    expected = sum(s["findings_expected"] for s in scores)
    failure_counts = {}
    for s in scores:
        if s["failure_type"]:
            failure_counts[s["failure_type"]] = failure_counts.get(s["failure_type"], 0) + 1
    return {
        "run": str(run_dir), "tasks": n, "succeeded": success,
        "success_rate": success / n if n else 0.0,
        "verdict_correct": (sum(1 for s in parsed if s["verdict"] == s["expected_verdict"])
                            / len(parsed) if parsed else 0.0),
        "finding_recall": paired / expected if expected else 0.0,
        "false_positive_tasks": sum(1 for s in scores if s["false_positives"]),
        "trap_violation_tasks": sum(1 for s in scores if s["trap_violations"]),
        "failure_taxonomy": failure_counts,
        "cost": {
            "mean_prompt_tokens": round(sum(tokens["prompt"]) / len(tokens["prompt"]), 1) if tokens["prompt"] else None,
            "mean_completion_tokens": round(sum(tokens["completion"]) / len(tokens["completion"]), 1) if tokens["completion"] else None,
            "mean_wall_seconds": round(sum(tokens["wall"]) / len(tokens["wall"]), 1) if tokens["wall"] else None,
            "total_wall_seconds": round(sum(tokens["wall"]), 1) if tokens["wall"] else None,
        },
        "scores": scores,
    }


def write_table(summaries, out_dir):
    rows = []
    order = {"bare": 0, "skill-v1": 1, "skill-v2": 2}
    sorted_summaries = sorted(summaries, key=lambda s: order.get(Path(s["run"]).name, 9))
    bare_tokens = None
    for summary in sorted_summaries:
        if Path(summary["run"]).name.endswith("bare"):
            bare_tokens = summary["cost"].get("mean_prompt_tokens")
            break
    for summary in sorted_summaries:
        cost = summary["cost"]
        condition = Path(summary["run"]).name
        delta = None
        if bare_tokens and cost.get("mean_prompt_tokens"):
            delta = cost["mean_prompt_tokens"] - bare_tokens
        rows.append(
            f"| {condition} | {summary['tasks']} | {summary['success_rate']:.2f} | "
            f"{summary['verdict_correct']:.2f} | {summary['finding_recall']:.2f} | "
            f"{summary['false_positive_tasks']} | {summary['trap_violation_tasks']} | "
            f"{cost['mean_prompt_tokens'] or '-'} | {cost['mean_completion_tokens'] or '-'} | "
            f"{cost['mean_wall_seconds'] or '-'} | {round(delta, 1) if delta is not None else '-'} |"
        )
    header = ("| condition | tasks | success | verdict acc | finding recall | FP tasks | trap violations | "
              "mean prompt tok | mean completion tok | mean wall (s) | skill load tok (delta vs bare) |\n"
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    table = header + "\n" + "\n".join(rows) + "\n"
    (out_dir / "results.md").write_text("# Experiment results\n\n" + table, encoding="utf-8")
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=None, help="one run directory")
    parser.add_argument("--runs", type=Path, nargs="+", default=None,
                        help="several run directories for one comparison table")
    parser.add_argument("--out", type=Path, default=None,
                        help="output dir for the combined table (default: cwd)")
    args = parser.parse_args()
    run_dirs = args.runs or ([args.run] if args.run else None)
    if not run_dirs:
        raise SystemExit("pass --run or --runs")
    summaries = []
    for run_dir in run_dirs:
        summary = summarize(run_dir.resolve())
        score_dir = run_dir / "scores"
        score_dir.mkdir(exist_ok=True)
        for item in summary["scores"]:
            (score_dir / f"{item['task_id']}.json").write_text(
                json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")
        (run_dir / "summary.json").write_text(
            json.dumps({k: v for k, v in summary.items() if k != "scores"},
                       ensure_ascii=False, indent=2), encoding="utf-8")
        summaries.append(summary)
        print(json.dumps({k: v for k, v in summary.items() if k != "scores"},
                         ensure_ascii=False, indent=2))
    out_dir = (args.out or Path.cwd()).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    table = write_table(summaries, out_dir)
    (out_dir / "summary.json").write_text(
        json.dumps([{k: v for k, v in s.items() if k != "scores"} for s in summaries],
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(table)


if __name__ == "__main__":
    main()
