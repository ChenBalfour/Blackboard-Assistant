"""Post-hoc paired checks using only released attempt-level data.

Run with Python 3.9+. Counts refer to strict success. The unit is a task,
so both repeats always move together. No calls or writes are made.
"""
from collections import Counter
import csv
from pathlib import Path
from statistics import median

TABLES = Path(__file__).resolve().parent / "tables"


def swaps(deltas):
    """Exact two-sided tail under within-task exchangeability of the two arms."""
    dist = Counter({0: 1})
    for value in deltas:
        step = Counter()
        for total, count in dist.items():
            step[total + value] += count
            step[total - value] += count
        dist = step
    observed = abs(sum(deltas))
    tail = sum(n for x, n in dist.items() if abs(x) >= observed)
    return tail / sum(dist.values())


def contrast(filename, left, right, expected_tasks):
    data = {}
    with (TABLES / (filename + ".csv")).open(encoding="utf8") as src:
        for row in csv.DictReader(src):
            if row["condition"] in (left, right):
                k = (row["task"], row["condition"], int(row["repeat"]))
                if k in data:
                    raise ValueError("Duplicate trial")
                data[k] = row
    tasks = sorted({k[0] for k in data})
    if len(tasks) != expected_tasks or len(data) != 4 * expected_tasks:
        raise ValueError("Incomplete paired data")
    diffs, costs, completed = [], [], []
    for task in tasks:
        block = [(data[task,left,i], data[task,right,i]) for i in (0,1)]
        diffs.append(sum(int(b["success"])-int(a["success"]) for a,b in block))
        costs.append(sum(int(b["tokens"])-int(a["tokens"]) for a,b in block) / 2)
        completed.extend((a,b) for a,b in block if "none" not in (a["verdict"],b["verdict"]))
    omitted = [(sum(diffs)-d)*50/(len(tasks)-1) for d in diffs]
    total = [sum(int(pair[j]["tokens"]) for pair in completed) for j in (0,1)]
    return dict(steps=dict(sorted(Counter(diffs).items())), swap_tail=round(swaps(diffs),5),
                leave_one_out_pp=[round(min(omitted),2),round(max(omitted),2)],
                lower_mean_token_tasks=sum(c < 0 for c in costs),
                median_task_token_change=median(costs), both_completed=len(completed),
                tokens_when_both_answer=[round(n/len(completed)) for n in total] if completed else [])


if __name__ == "__main__":
    for args in [("trials","bare","skill-v1",24), ("trials","skill-v1","skill-v2",24),
                 ("transfer-trials","skill-v2","v3a",20), ("extension-trials","typed-bare","v3a",20)]:
        print(args[1], "to", args[2], contrast(*args))
