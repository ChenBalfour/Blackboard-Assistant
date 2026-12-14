"""Run the full A9 experiment: all three conditions, then score and tabulate.

One command reproduces the headline table (run from experiments/harness):

  python run_experiment.py --tasks ../tasks/heldout --tag exp-001 --model deepseek-chat

With --stub it runs the perfect-agent smoke test end to end without an API key.
Results land in experiments/runs/<tag>-<condition>/ and experiments/results/<tag>/.
"""

import argparse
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", required=True, type=Path, help="task set dir")
    parser.add_argument("--tag", required=True, help="run tag, e.g. exp-001")
    parser.add_argument("--model", default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--max-steps", type=int, default=12)
    parser.add_argument("--stub", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args()

    tasks = args.tasks.resolve()
    run_dirs = []
    for condition in CONDITIONS:
        out = EXPERIMENTS / "runs" / f"{args.tag}-{condition}"
        run_dirs.append(out)
        command = [HERE / "run_condition.py", "--condition", condition,
                   "--tasks", tasks, "--out", out]
        if args.model:
            command += ["--model", args.model]
        if args.seed is not None:
            command += ["--seed", args.seed]
        command += ["--max-steps", args.max_steps]
        if args.stub:
            command += ["--stub"]
        if args.limit:
            command += ["--limit", args.limit]
        if args.only:
            command += ["--only", *args.only]
        run(command)

    results_dir = EXPERIMENTS / "results" / args.tag
    run([HERE.parent / "rubric" / "score.py", "--runs", *run_dirs,
         "--out", results_dir])
    print(f"\nresults: {results_dir / 'results.md'}")


if __name__ == "__main__":
    main()
