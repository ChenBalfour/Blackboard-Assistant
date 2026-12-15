"""Secondary diagnostic. Extend coverage, keeping old scores and original judge sample intact."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import csv
import json
import random
import re
import sys

from budget import Ledger, BASE, request, StopBudget
from run import original, MODEL, EXP
sys.path.insert(0,str(EXP/"rubric"))
from judge import JUDGE_INSTRUCTIONS
from score import parse_output

PUBLISHED=EXP/"audit/tables"


def read(path):
    return json.loads(path.read_text("utf-8"))


def items(group):
    new=group=="transfer"
    with (PUBLISHED/("transfer-trials.csv" if new else "trials.csv")).open(encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    if not new:
        rows=[r for r in rows if int(r["task"][1:])>8]
    random.Random(6052).shuffle(rows)
    return rows


def grade(group,r,ledger):
    tid,seed,c=r["task"],r["repeat"],r["condition"]
    new=group=="transfer"
    folder=BASE/group/f"s{seed}-{c}" if new else EXP/"runs"/f"exp-001-s{seed}-{c}"
    key=EXP/("followup/transfer" if new else "tasks")/"answers"/(tid+".json")
    log=read(folder/(tid+".json"))
    dest=BASE/"judge-audit"/f"{group}-{seed}-{c}-{tid}.json"
    if dest.exists():
        return read(dest)
    output=parse_output(log.get("final_text",""))
    if not output:
        return {"pass":False,"kind":"no answer"}
    expected=read(key)
    data={"expected_verdict":expected["final_verdict"],
          "expected_findings":[{"requirement":e.get("requirement"),"status":e["status"],
                  "source":e.get("source_id"),"required_evidence":e.get("required_evidence",[]),
                  "action":e.get("action","")} for e in expected["expected_findings"]],
          "agent_output":{k:output.get(k) for k in ("findings","verdict","blocking","advisory")}}
    raw=json.dumps(data,ensure_ascii=False)
    raw=re.sub(r'(?i)[a-z]:[\\/]+(?:[^\\/" ]+[\\/]+)+', 'workspace/', raw)
    raw=re.sub(r"(?i)[a-z]:(?:[\\/]+[^\\/\" ]+)*?[\\/]+dm-h\d{2}-[a-z0-9_-]+", "workspace",raw)
    raw=re.sub(r"(?i)dm-h\d{2}-[a-z0-9_-]+", "workspace",raw)
    json.loads(raw)
    if re.search(r"(?i)exp-001|skill-v[12]|[a-z]:\\\\|[a-z]:/users/",raw):
        raise ValueError("Unexpected path or arm cue")
    payload=dict(model=MODEL, response_format={"type":"json_object"},seed=0,temperature=0.0,stream=False,
                 messages=[dict(role="system",content=JUDGE_INSTRUCTIONS),dict(role="user",content=raw)])
    reply=request(payload,"judge/"+dest.stem,ledger,original.API_KEY,output_limit=384)
    parsed=parse_output(reply["choices"][0]["message"].get("content","")) or {}
    result={"pass":parsed.get("pass"),"kind":"model" if type(parsed.get("pass")) is bool else "unparseable",
            "reason":parsed.get("reason"),"model":reply["model"],"usage":reply["usage"]}
    dest.write_text(json.dumps(result),encoding="utf-8")
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("group",choices=["remaining","transfer"])
    p.add_argument("--workers",type=int,default=3)
    p.add_argument("--online",action="store_true",required=True)
    args=p.parse_args()
    ledger=Ledger()
    (BASE/"judge-audit").mkdir(exist_ok=True)
    group=args.group
    rows=items(group)
    with ledger.exclusive(),ThreadPoolExecutor(max_workers=min(args.workers,5)) as pool:
        results=list(pool.map(lambda r:grade(group,r,ledger),rows))
    data=[]
    for row,result in zip(rows,results):
        dt={k:row[k] for k in ("task","condition","repeat","success")}
        dt["kind"]=result["kind"]
        dt["judge"]=int(result["pass"]) if type(result["pass"]) is bool else ""
        dt["tokens"]=result.get("usage",{}).get("total_tokens",0)
        data.append(dt)
    with (PUBLISHED/f"judge-{group}.csv").open("w",encoding="utf-8",newline="") as out:
        w=csv.DictWriter(out,fieldnames=list(data[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(data)
    valid=[x for x in data if x["kind"]=="model"]
    print(group, "records",len(rows),"model responses",len(valid),
          "agreements",sum(int(x["success"])==x["judge"] for x in valid),ledger.stats())


if __name__=="__main__":
    main()
