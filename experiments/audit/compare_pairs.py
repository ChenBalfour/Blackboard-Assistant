"""Descriptive subgroup analysis and a matched accounting of completed reviews."""
from collections import Counter, defaultdict
import argparse
import csv
from io import StringIO
from pathlib import Path
from statistics import mean
from check_tables import trials

HERE = Path(__file__).resolve().parent
ARMS = {"original": ("", ("bare", "skill-v1", "skill-v2")),
        "transfer": ("transfer-", ("skill-v2", "v3a")),
        "extension": ("extension-", ("typed-bare", "typed-v1", "v3a"))}
COMPARISONS = (("original", "bare", "skill-v1"), ("original", "skill-v1", "skill-v2"),
               ("transfer", "skill-v2", "v3a"), ("extension", "typed-bare", "v3a"))


def match(data, arm1, arm2):
    """Pair attempts by task ID and repeat ID. A missing answer is still an attempt."""
    def index(arm):
        selected = [r for r in data if r["condition"] == arm]
        result = {(r["task"], r["repeat"]): r for r in selected}
        if len(result) != len(selected):
            raise ValueError(f"Duplicate keys in {arm}")
        return result
    a, b = index(arm1), index(arm2)
    if not a or a.keys() != b.keys():
        raise ValueError(f"Incomplete pair {arm1}, {arm2}")
    out = []
    for k in sorted(a):
        x, y = a[k], b[k]
        if x["expected"] != y["expected"]:
            raise ValueError(f"Different answer keys for {k}")
        flags = (x["verdict"] != "none", y["verdict"] != "none")
        cohort = {(True, True): "both", (False, True): "alternative_only",
                  (True, False): "reference_only", (False, False): "neither"}[flags]
        out.append((x, y, cohort))
    return out


def paired_summary(study, arm1, arm2, pairs, cohort):
    selected = [(x,y) for x,y,g in pairs if cohort in ("all", g)]
    cell = Counter((x["success"], y["success"]) for x,y in selected)
    return dict(study=study, reference=arm1, alternative=arm2, answered=cohort,
                attempts=len(selected), both_pass=cell[1,1], gained=cell[0,1],
                lost=cell[1,0], neither_pass=cell[0,0],
                reference_pass=cell[1,1]+cell[1,0], alternative_pass=cell[1,1]+cell[0,1],
                net=cell[0,1]-cell[1,0],
                reference_correct_verdict=sum(x["expected"]==x["verdict"] for x,_ in selected),
                alternative_correct_verdict=sum(y["expected"]==y["verdict"] for _,y in selected))


def stratify(study, items, conditions, meta):
    """Only group by input features. Task families can overlap across grouping axes."""
    groups = defaultdict(list)
    for r in items:
        task = meta[r["task"]]
        if task["tier"] and int(task["tier"]) != r["tier"]:
            raise ValueError("Frozen tier mismatch")
        for field, value in task.items():
            if field != "task" and value != "":
                groups[field, value, r["condition"]].append(r)
    for axis, value in sorted({(k,v) for k,v,_ in groups}):
        ref = groups[axis, value, conditions[0]]
        for arm in conditions:
            data = groups[axis, value, arm]
            if {(x["task"], x["repeat"]) for x in data} != {(x["task"], x["repeat"]) for x in ref}:
                raise ValueError("Unmatched strata")
            counts = Counter(x["task"] for x in data)
            if set(counts.values()) != {2}:
                raise ValueError("Need both repeats")
            good = sum(x["success"] for x in data)
            yield dict(study=study, axis=axis, value=value, condition=arm,
                       tasks=len(counts), attempts=len(data), success=good,
                       delta_vs_first_pp=round(100*(good-sum(x["success"] for x in ref))/len(data), 2),
                       unanswered=sum(x["verdict"]=="none" for x in data),
                       false_blocks=sum(x["expected"]=="pass" and x["verdict"]=="fail" for x in data),
                       compliant=sum(x["expected"]=="pass" for x in data),
                       false_clearance=sum(x["expected"]=="fail" and x["verdict"]=="pass" for x in data),
                       required_fail=sum(x["expected"]=="fail" for x in data),
                       mean_tokens=round(mean(x["tokens"] for x in data), 2),
                       mean_seconds=round(mean(x["seconds"] for x in data), 3))


def outputs():
    with (HERE / "groups.csv").open(encoding="utf-8", newline="") as handle:
        labels = list(csv.DictReader(handle))
    meta = {r["task"]: r for r in labels}
    if len(labels) != 44 or len(meta) != 44:
        raise ValueError("Need one row per held-out or transfer task")
    datasets = {study: trials(prefix) for study,(prefix,_) in ARMS.items()}
    by_type, decomp, per_pair, failure = [], [], [], []
    for study, (_, conditions) in ARMS.items():
        d = datasets[study]
        by_type.extend(stratify(study, d, conditions, meta))
    for name in ("", "dev-", "replay-", "transfer-", "extension-"):
        d = trials(name)
        freq = Counter((r["condition"], r["failure"] or "success") for r in d)
        for (arm, reason), n in sorted(freq.items()):
            failure.append(dict(study=name.rstrip("-") or "original", condition=arm,
                                first_failure=reason, attempts=n))
    for study, arm1, arm2 in COMPARISONS:
        pairs = match(datasets[study], arm1, arm2)
        for group in ("all", "both", "alternative_only", "reference_only", "neither"):
            decomp.append(paired_summary(study, arm1, arm2, pairs, group))
        for x,y,g in pairs:
            per_pair.append(dict(study=study, reference=arm1, alternative=arm2,
                                 task=x["task"], repeat=x["repeat"], answered=g,
                                 reference_success=x["success"], alternative_success=y["success"],
                                 delta=y["success"]-x["success"]))
    return {"strata": by_type, "matched": decomp, "pair-rows": per_pair, "failure-types": failure}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate the four derived tables")
    args = parser.parse_args()
    for name, data in outputs().items():
        buf = StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
        path = HERE / "tables" / (name+".csv")
        if args.write:
            path.write_bytes(buf.getvalue().encode())
        elif path.read_text("utf-8") != buf.getvalue():
            raise ValueError(f"{path.name} differs from the trial rows")
        print(name, len(data), "rows", "generated" if args.write else "verified")
        if name == "matched":
            for r in data:
                if r["study"] == "transfer" and r["attempts"]:
                    print("  ", r["answered"], "n", r["attempts"], "pass",
                          r["reference_pass"], "vs", r["alternative_pass"],
                          "gained", r["gained"], "lost", r["lost"])


if __name__ == "__main__":
    main()
