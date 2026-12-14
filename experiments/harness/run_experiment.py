"""Run the full A9 experiment: all three conditions (optionally over several
seeds), then score and tabulate per seed plus a cross-seed summary.

One command reproduces the headline table (run from experiments/harness):

  python run_experiment.py --tasks ../tasks/heldout --tag exp-001 \
      --model deepseek-chat --seeds 0 1

With --stub it runs the perfect-agent smoke test end to end without an API key.
Results land in experiments/runs/<tag>-s<seed>-<condition>/ and
experiments/results/<tag>/ (per-seed tables plus summary.md).
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parent
CONDITIONS = ("bare", "skill-v1", "skill-v2")


def run(command):
    print(" ".join(map(str, command)))
    result = subprocess.run([sys.executable, "-B", *map(str, command)])
    if result.returncode != 0:
        raise SystemExit(f"step failed: {' '.join(map(str, command))}")


def score_seed(tag, seed, run_dirs):
    results_dir = EXPERIMENTS / "results" / tag / f"seed-{seed}"
    run([HERE.parent / "rubric" / "score.py", "--runs", *run_dirs,
         "--out", results_dir])
    return results_dir


def aggregate(tag, seeds):
    """Mean and min-max per condition across seeds."""
    base = EXPERIMENTS / "results" / tag
    conditions = {}
    for seed in seeds:
        payload = json.loads((base / f"seed-{seed}" / "summary.json")
                             .read_text(encoding="utf-8"))
        for item in payload:
            name = Path(item["run"]).name.split(f"-s{seed}-")[-1]
            conditions.setdefault(name, []).append(item)
    lines = ["# Cross-seed summary", "",
             "| condition | seeds | success mean | success range | verdict acc mean | recall mean | prompt tok mean | wall (s) mean |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    aggregate_json = {}
    for name, items in sorted(conditions.items()):
        rates = [i["success_rate"] for i in items]
        verdicts = [i["verdict_correct"] for i in items]
        recalls = [i["finding_recall"] for i in items]
        prompts = [i["cost"]["mean_prompt_tokens"] for i in items
                   if i["cost"].get("mean_prompt_tokens")]
        walls = [i["cost"]["mean_wall_seconds"] for i in items
                 if i["cost"].get("mean_wall_seconds")]
        mean = lambda xs: sum(xs) / len(xs) if xs else None  # noqa: E731
        row = {
            "condition": name,
            "seeds": len(items),
            "success_mean": round(mean(rates), 3) if rates else None,
            "success_min": min(rates) if rates else None,
            "success_max": max(rates) if rates else None,
            "verdict_acc_mean": round(mean(verdicts), 3) if verdicts else None,
            "recall_mean": round(mean(recalls), 3) if recalls else None,
            "prompt_tokens_mean": round(mean(prompts), 1) if prompts else None,
            "wall_seconds_mean": round(mean(walls), 1) if walls else None,
        }
        aggregate_json[name] = row
        lines.append(
            f"| {name} | {row['seeds']} | {row['success_mean'] or '-'} | "
            f"{round(row['success_min'], 3) if row['success_min'] is not None else '-'}–"
            f"{round(row['success_max'], 3) if row['success_max'] is not None else '-'} | "
            f"{row['verdict_acc_mean'] or '-'} | {row['recall_mean'] or '-'} | "
            f"{row['prompt_tokens_mean'] or '-'} | {row['wall_seconds_mean'] or '-'} |")
    (base / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (base / "summary.json").write_text(json.dumps(aggregate_json, indent=2),
                                       encoding="utf-8")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", required=True, type=Path, help="task set dir")
    parser.add_argument("--tag", required=True, help="run tag, e.g. exp-001")
    parser.add_argument("--model", default=None)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1],
                        help="seed values; default: 0 1")
    parser.add_argument("--max-steps", type=int, default=20)
    parser.add_argument("--stub", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args()

    tasks = args.tasks.resolve()
    for seed in args.seeds:
        run_dirs = []
        for condition in CONDITIONS:
            out = EXPERIMENTS / "runs" / f"{args.tag}-s{seed}-{condition}"
            run_dirs.append(out)
            command = [HERE / "run_condition.py", "--condition", condition,
                       "--tasks", tasks, "--out", out]
            if args.model:
                command += ["--model", args.model]
            command += ["--seed", seed, "--max-steps", args.max_steps]
            if args.stub:
                command += ["--stub"]
            if args.limit:
                command += ["--limit", args.limit]
            if args.only:
                command += ["--only", *args.only]
            run(command)
        score_seed(args.tag, seed, run_dirs)
    table = aggregate(args.tag, args.seeds)
    print(table)
    print(f"\nresults: {EXPERIMENTS / 'results' / args.tag}")


if __name__ == "__main__":
    main()
