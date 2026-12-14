"""Condition-blind LLM judge: secondary scoring evidence for a finished run.

For a sample of tasks the judge sees the frozen expected findings (without
match keywords or trap ids) plus the agent's output JSON — never the condition
name — and answers whether the review passes the rubric. Agreement with the
programmatic scorer is reported per task.

Usage:
  python judge.py --run ../runs/exp-001-s0-skill-v2 --sample 8 --model deepseek-chat
  python judge.py --run ../runs/exp-001-s0-skill-v2 --sample 8 --stub   # offline smoke
"""

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "harness"))

from score import ANSWERS, parse_output, load_answer  # noqa: E402
from run_condition import call_api, load_dotenv, REPO_ROOT  # noqa: E402

load_dotenv(REPO_ROOT / ".env")

JUDGE_INSTRUCTIONS = (
    "You are an evaluation judge for a delivery-check review. You will see "
    "(1) the expected findings for a submission-check task and (2) an agent's "
    "review of that task. Judge the agent's review against these criteria:\n"
    "1. Every expected finding is reported with the correct status "
    "(PASS/FAIL/UNKNOWN/N/A).\n"
    "2. For every expected FAIL the agent's evidence mentions the required "
    "evidence items and gives a next action.\n"
    "3. The agent reports no extra blocking failure that is not an expected "
    "FAIL finding.\n"
    "4. The agent's overall verdict equals the expected verdict.\n"
    "All criteria must hold for pass=true. Answer with exactly one JSON "
    'object: {"pass": true|false, "reason": "one sentence naming the first '
    'violated criterion, or confirming compliance"}'
)


def judge_one(answer, output, model, stub, programmatic_success):
    if stub:
        return {"pass": programmatic_success,
                "reason": "stub judge: agreement with the programmatic scorer"}
    expected = [
        {"requirement": e.get("requirement"), "source": e.get("source_id"),
         "status": e["status"], "required_evidence": e.get("required_evidence", []),
         "action": e.get("action", "")}
        for e in answer.get("expected_findings", [])
    ]
    agent_output = {
        "findings": output.get("findings"), "verdict": output.get("verdict"),
        "blocking": output.get("blocking"), "advisory": output.get("advisory"),
    }
    payload = {"expected_verdict": answer.get("final_verdict"),
               "expected_findings": expected, "agent_output": agent_output}
    response = call_api(model,
                        [{"role": "system", "content": JUDGE_INSTRUCTIONS},
                         {"role": "user",
                          "content": json.dumps(payload, ensure_ascii=False)}],
                        tools=None, seed=0, temperature=0.0)
    text = response["choices"][0]["message"].get("content") or "{}"
    verdict = parse_output(text) or {}
    return {"pass": bool(verdict.get("pass")),
            "reason": str(verdict.get("reason", "no reason"))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--sample", type=int, default=8)
    parser.add_argument("--model", default=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"))
    parser.add_argument("--stub", action="store_true")
    args = parser.parse_args()

    run_dir = args.run.resolve()
    score_dir = run_dir / "scores"
    if not score_dir.exists():
        raise SystemExit("run has no scores/ dir; run the programmatic scorer first")
    judge_dir = run_dir / "judge"
    judge_dir.mkdir(exist_ok=True)

    tasks = sorted(p.stem for p in score_dir.glob("*.json"))[:args.sample]
    rows = []
    for task_id in tasks:
        log = json.loads((run_dir / f"{task_id}.json").read_text(encoding="utf-8"))
        answer = load_answer(task_id)
        output = parse_output(log.get("final_text", ""))
        programmatic = json.loads((score_dir / f"{task_id}.json")
                                  .read_text(encoding="utf-8"))
        if output is None:
            rows.append({"task_id": task_id, "judge_pass": False,
                         "programmatic_success": programmatic["success"],
                         "agreement": programmatic["success"] is False,
                         "reason": "agent output unparseable"})
            continue
        verdict = judge_one(answer, output, args.model, args.stub,
                            programmatic["success"])
        agreement = (verdict["pass"] == programmatic["success"])
        rows.append({"task_id": task_id, "judge_pass": verdict["pass"],
                     "programmatic_success": programmatic["success"],
                     "agreement": agreement, "reason": verdict["reason"]})
    summary = {
        "run": str(run_dir), "sample": len(rows), "model": args.model,
        "stub": args.stub,
        "agreement_rate": round(sum(1 for r in rows if r["agreement"]) / len(rows), 3)
        if rows else 0.0,
        "rows": rows,
    }
    (judge_dir / "judge.json").write_text(json.dumps(summary, ensure_ascii=False,
                                                     indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"},
                     ensure_ascii=False, indent=2))
    for row in rows:
        print(f"  {row['task_id']}: judge={row['judge_pass']} "
              f"programmatic={row['programmatic_success']} "
              f"agreement={row['agreement']}")


if __name__ == "__main__":
    main()
