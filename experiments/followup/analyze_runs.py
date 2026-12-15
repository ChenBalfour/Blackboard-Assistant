"""Compute follow-up results from complete trial logs, without editing answers or logs."""
import collections
from pathlib import Path
import sys
import hashlib
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"audit"))
from analyze import read, write_csv, EXP, PUBLISHED, score, trial, summarize, paired
from budget import BASE, Ledger
from protocol import schemas

TRANSFER = EXP / "followup/transfer"
SPLITS = {
    "dev": (["skill-v2","v3a","v3b","v3c"], "d", 4),
    "replay": (["v3a","v3b","v3c"],"h",24),
    "transfer": (["skill-v2","v3a"],"t",20)
}


def verify_set():
    for line in (TRANSFER/"manifest.sha256").read_text("utf-8").splitlines():
        digest, name = line.split("  ",1)
        if hashlib.sha256((TRANSFER/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed input " + name)


def extract(split,variants,prefix,size):
    rows = []
    keys = TRANSFER/"answers" if prefix=="t" else EXP/"tasks/answers"
    with patch.object(score,"ANSWERS",keys):
        for c in variants:
            for seed in (0,1):
                folder=BASE/split/f"s{seed}-{c}"
                expected={f"{prefix}{i:02d}" for i in range(1,size+1)}
                assert {p.stem for p in folder.glob("*.json")}==expected,folder
                for t in sorted(expected):
                    raw=read(folder/(t+".json"))
                    assert (raw["task_id"],raw["seed"],raw["condition"])==(t,seed,c)
                    assert raw["resolved_model"]=="deepseek-flash"
                    s=score.score_task(folder,t)
                    tier=read(EXP/"tasks/heldout"/t/"meta.json")["tier"] if prefix=="h" else 0
                    rows.append(trial(s,raw,tier))
    return rows


def main():
    verify_set()
    totals = 0
    for split,(variants,prefix,size) in SPLITS.items():
        rows = extract(split,variants,prefix,size)
        totals+=sum(r["tokens"] for r in rows)
        stats=summarize(rows)
        print(split, len(rows),'runs',sum(r["tokens"] for r in rows),'tokens')
        for s in stats:
            print(s['condition'],s['successes'],s['n'],'verdict',s['correct_verdict'],
                  'first',s['first_valid'],s['checker_runs'],'errors',s['rule_errors'],s['checker_calls'],
                  'budget',s['exhausted'],'tokens',s['mean_tokens'],'sec',s["mean_seconds"],'cache',s["cache_hits"])
        write_csv(PUBLISHED/f"{split}-trials.csv",rows)
        write_csv(PUBLISHED/f"{split}-summary.csv",stats)
        effect=[paired(rows,a,b) for a,b in zip(variants,variants[1:])]
        write_csv(PUBLISHED/f"{split}-paired.csv",effect)
        print(effect)
    extra=extract("transfer",["typed-bare","typed-v1","v3a"],"t",20)
    extra_totals=sum(r["tokens"] for r in extra if r["condition"]!="v3a")
    totals+=extra_totals
    write_csv(PUBLISHED/"extension-trials.csv",extra)
    write_csv(PUBLISHED/"extension-summary.csv",summarize(extra))
    write_csv(PUBLISHED/"extension-paired.csv", [paired(extra,a,b) for a,b in
        [("typed-bare","typed-v1"),("typed-v1","v3a"),("typed-bare","v3a")]])
    print("Trial tokens",totals,"API usage ledger",Ledger().stats())
    assert Ledger().stats()["confirmed"]>=totals


if __name__=="__main__":
    main()
