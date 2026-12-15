"""Summary statistics for anonymized trial rows. No model or file access."""
from collections import defaultdict
import random
from statistics import mean


def summarize(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["condition"]].append(r)
    summary = []
    for c, li in groups.items():
        n = len(li)
        calls = [r for r in li if r["checker_calls"]]
        mean_of = lambda field: round(mean(r[field] for r in li), 3)
        total = lambda field: sum(r[field] for r in li)
        parsed = sum(r["verdict"] != "none" for r in li)
        correct = sum(r["expected"] == r["verdict"] for r in li)
        row = dict(condition=c,n=n,successes=total("success"),success_rate=round(total("success")/n, 5),
                   correct_verdict=correct, parsed=parsed, incorrect_clearance=sum(
                       r["expected"] == "fail" and r["verdict"] == "pass" for r in li),
                   incorrect_rejection=sum(r["expected"] == "pass" and r["verdict"] == "fail" for r in li),
                   exhausted=total("exhausted"), mean_prompt=mean_of("prompt"),
                   mean_completion=mean_of("completion"), mean_tokens=mean_of("tokens"),
                   mean_seconds=mean_of("seconds"), mean_steps=mean_of("steps"),
                   checker_runs=len(calls), first_valid=sum(r["first_valid"] for r in calls),
                   checker_calls=total("checker_calls"), rule_errors=total("rule_errors"),
                   repeated_requests=total("repeated_requests"), cache_hits=total("cache_hits"))
        for v in ("fail","pass","unknown"):
            chunk = [r for r in li if r["expected"] == v]
            row[v+"_successes"] = sum(r["success"] for r in chunk)
            row[v+"_count"] = len(chunk)
        summary.append(row)
    return summary


def paired(rows, first, second):
    """Sample tasks with replacement, keeping paired repeats together."""
    def task_scores(condition):
        series = defaultdict(list)
        for r in rows:
            if r["condition"] == condition:
                series[r["task"]].append(r["success"])
        return series
    a, b = task_scores(first), task_scores(second)
    if set(a) != set(b) or not a:
        raise ValueError("Unmatched tasks")
    diffs = [mean(b[t])-mean(a[t]) for t in sorted(a)]
    rng = random.Random(6052)
    n = len(diffs)
    values = sorted(sum(rng.choices(diffs,k=n))/n for _ in range(20000))
    return dict(reference=first, alternative=second, tasks=n, delta_pp=round(100*mean(diffs),2),
                lower_pp=round(100*values[499],2), upper_pp=round(100*values[19499],2),
                better=sum(v>0 for v in diffs), tied=diffs.count(0), worse=sum(v<0 for v in diffs))
