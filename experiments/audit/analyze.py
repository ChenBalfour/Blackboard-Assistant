"""Replay the untouched scorer, generate trial-level data and paired descriptive statistics."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EXP, ROOT = HERE.parent, HERE.parents[1]
sys.path[:0] = [str(EXP / "rubric"), str(EXP / "followup")]
from metrics import paired, summarize
import score
from protocol import rule_status, key

ORDER = ("bare", "skill-v1", "skill-v2")
RESULTS = EXP / "results" / "exp-001"
PRIVATE = ROOT / "private"
PUBLISHED = HERE / "tables"


def read(path):
    return json.loads(path.read_text("utf-8"))


def write_csv(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def inspect_calls(log):
    issues, keys = [], []
    for call in log["tool_calls"]:
        if call["name"] != "run_checker":
            continue
        try:
            args = json.loads(call["arguments"])
            issues.append(rule_status(args))
            keys.append(key(call["name"], args))
        except (json.JSONDecodeError, TypeError):
            issues.append("malformed")
            keys.append(str(call.get("arguments")))
    return dict(checker_calls=len(issues), rule_errors=sum(s != "valid" for s in issues),
                first_valid=int(issues[0] == "valid") if issues else "",
                first_valid_index=issues.index("valid")+1 if "valid" in issues else "",
                repeated_requests=len(keys)-len(set(keys)),
                cache_hits=sum(int(t.get("cached", False)) for t in log["tool_calls"]))


def trial(s, raw, tier):
    return dict(task=s["task_id"], tier=tier, condition=s["condition"], repeat=s["seed"],
                expected=s["expected_verdict"], verdict=s["verdict"] or "none",
                success=int(s["success"]), failure=s["failure_type"] or "",
                exhausted=int(raw.get("error") == "step budget exhausted without a final answer"),
                steps=raw["steps"], first_prompt=raw.get("first_prompt_tokens", ""),
                prompt=s["usage"]["prompt_tokens"], completion=s["usage"]["completion_tokens"],
                tokens=s["usage"]["total_tokens"], seconds=round(s["wall_seconds"], 5),
                **inspect_calls(raw))


def original_rows():
    rows = []
    for seed in (0, 1):
        saved = read(RESULTS / f"seed-{seed}" / "summary.json")
        for idx, condition in enumerate(ORDER):
            folder = EXP / "runs" / f"exp-001-s{seed}-{condition}"
            fresh = score.summarize(folder)
            if any(fresh[k] != v for k, v in saved[idx].items() if k != "run"):
                raise ValueError(f"Re-scoring differs for {folder.name}")
            for s in fresh["scores"]:
                raw = read(folder / (s["task_id"] + ".json"))
                assert (raw["task_id"], raw["condition"], raw["seed"], raw["max_steps"]) == (
                    s["task_id"], condition, seed, 20)
                rows.append(trial(s, raw, raw["meta"]["tier"]))
    expected = {(f"h{n:02d}", c, r) for n in range(1, 25) for c in ORDER for r in range(2)}
    assert len(rows) == 144 and {(r["task"], r["condition"], r["repeat"]) for r in rows} == expected
    return rows


def main():
    rows = original_rows()
    write_csv(PUBLISHED / "trials.csv", rows)
    write_csv(PUBLISHED / "summary.csv", summarize(rows))
    write_csv(PUBLISHED / "paired.csv", [paired(rows, a, b) for a,b in
              [(ORDER[0],ORDER[1]),(ORDER[1],ORDER[2]),(ORDER[0],ORDER[2])]])
    failures = Counter((r["condition"],r["failure"] or "success") for r in rows)
    write_csv(PUBLISHED / "failures.csv", [dict(condition=c,first_failure=e,n=v)
                for (c,e),v in sorted(failures.items())])
    judge = []
    for d in sorted((EXP/"runs").glob("exp-001-s*")):
        for r in read(d/"judge/judge.json")["rows"]:
            judge.append((r["programmatic_success"], r["judge_pass"]))
    print("Reproduced all six tables.",len(rows),"trials.",len(judge),"judge rows.",Counter(judge))


if __name__ == "__main__":
    main()
