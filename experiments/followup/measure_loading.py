"""Meter original first-request prompt tokens only. Never use probe outputs for scoring."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from run import prompts, original, MODEL, schemas, EXP
from budget import BASE, Ledger, request

VARIANTS = ("bare","skill-v1","skill-v2")
TARGET = EXP/"audit/tables/first-request.csv"


def probe(job):
    seed,task,c = job
    dest = BASE/"meter"/f"{seed}-{task}-{c}.json"
    if dest.exists():
        return json.loads(dest.read_text("utf-8"))
    meta=json.loads((EXP/"tasks/heldout"/task/"meta.json").read_text("utf-8"))
    payload=dict(messages=prompts(c,meta),model=MODEL,tools=schemas(c),tool_choice="auto",
                 response_format={"type":"json_object"},temperature=0.0,seed=seed,stream=False)
    r=request(payload,"meter/"+dest.stem,ledger,original.API_KEY,output_limit=1)
    row=dict(repeat=seed,task=task,condition=c,model=r["model"],prompt=r["usage"]["prompt_tokens"],
             completion=r["usage"]["completion_tokens"])
    dest.write_text(json.dumps(row),encoding="utf-8")
    return row


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--online",action="store_true",required=True)
    args=p.parse_args()
    ledger=Ledger()
    jobs=[(s,f"h{i:02d}",c) for s in range(2) for i in range(1,25) for c in VARIANTS]
    (BASE/"meter").mkdir(exist_ok=True)
    with ledger.exclusive(), ThreadPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(probe,jobs))
    with TARGET.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for c in VARIANTS:
        print(c,mean(x['prompt'] for x in rows if x["condition"]==c))
    print(ledger.stats())
