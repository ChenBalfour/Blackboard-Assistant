"""Create an offline masked rating page or compare a completed export with frozen evidence."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import re
import secrets
import zipfile

from analyze import read, EXP, HERE, PRIVATE, ORDER, write_csv
import score

OUT = PRIVATE / "review"
KEY = OUT / "mapping.json"
RATINGS = {"accept", "reject", "unsure"}
CATEGORIES = {"", "scope", "verdict", "coverage", "evidence", "duplicate", "other"}


def sample():
    conflicts, agree, later = [], defaultdict(list), defaultdict(list)
    for c in ORDER:
        for s in range(2):
            d = EXP/"runs"/f"exp-001-s{s}-{c}"
            judge = {row["task_id"]: row for row in read(d/"judge/judge.json")["rows"]}
            for sc in score.summarize(d)["scores"]:
                tid = sc["task_id"]
                j = judge.get(tid)
                item = dict(task=tid, condition=c, seed=s, machine=sc["success"],
                            judge=j["judge_pass"] if j else None)
                if j:
                    assert j["programmatic_success"] == item["machine"]
                    if j["agreement"]:
                        agree[c,s].append(dict(item, group="agreement"))
                    else:
                        conflicts.append(dict(item, group="disagreement"))
                elif sc["verdict"] in score.VERDICTS:
                    tier = read(d/(tid+".json"))["meta"]["tier"]
                    later[tier].append(dict(item, group=f"tier{tier}"))
    assert len(conflicts)==19
    rng = random.Random(20261215)
    chosen = conflicts + [rng.choice(group) for group in agree.values()]
    for tier in (2,3,4):
        chosen.extend(rng.sample(later[tier], 3))
    random.SystemRandom().shuffle(chosen)
    return {secrets.token_hex(4): item for item in chosen}


def material(item):
    tid = item["task"]
    folder = EXP / "tasks/heldout" / tid
    meta = read(folder/"meta.json")
    target = folder / meta["target"]
    if not target.exists():
        contents = "[目标不存在]"
    else:
        try:
            with zipfile.ZipFile(target) as archive:
                contents = "\n".join(f"{f.filename}  ({f.file_size} B)" for f in archive.infolist())
        except zipfile.BadZipFile:
            contents = "[无法读取 ZIP 目录]"
    notice = folder/"notice.md"
    log = read(EXP/"runs"/f"exp-001-s{item['seed']}-{item['condition']}"/(tid+".json"))
    out = score.parse_output(log["final_text"])
    if not out:
        raise ValueError("This audit samples completed evaluations only")
    fields = {k:out.get(k) for k in ("verdict","coverage","findings","blocking","advisory")}
    return dict(context=meta["student_context"], brief=(folder/"brief.md").read_text("utf-8").strip(),
                notice=notice.read_text("utf-8").strip() if notice.exists() else "",
                target=target.name, entries=contents, work="\n".join(sorted(
                    f.relative_to(folder).as_posix() for f in (folder/"work").rglob("*") if f.is_file())),
                output=fields)


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    if not KEY.exists():
        mapping = sample()
        with KEY.open("x",encoding="utf-8") as f:
            json.dump(mapping, f, indent=2)
    mapping=read(KEY)
    public=[dict(id=uid, **material(item)) for uid,item in mapping.items()]
    payload=json.dumps(public,ensure_ascii=False)
    # Strip disposable workspace names from prose, keeping relative evidence.
    payload=re.sub(r"(?i)[A-Z]:(?:[\\/]+[^\\/\" ]+)*?[\\/]+dm-h\d{2}-[a-z0-9_-]+", "workspace", payload)
    payload=re.sub(r"(?i)dm-h\d{2}-[a-z0-9_-]+", "workspace", payload)
    if re.search(r"(?i)skill-v[12]|exp-001|programmatic_success|judge_pass|[a-z]:\\\\|[a-z]:/users/",payload):
        raise ValueError("Unexpected identifier in blinded page")
    json.loads(payload)
    page=(HERE/"review_template.html").read_text("utf-8").replace("__DATA__",payload.replace("<",r"\u003c"))
    page=page.replace("__UID__",hashlib.sha256(payload.encode()).hexdigest()[:16])
    (OUT/"review.html").write_text(page,encoding="utf-8")
    print(OUT/"review.html",len(public),"records. Keep mapping.json separate.")


def agreement(pairs):
    if not pairs:
        return {"n":0}
    n=len(pairs)
    observed=sum(a==b for a,b in pairs)/n
    a=sum(a for a,b in pairs)/n
    b=sum(b for a,b in pairs)/n
    expected=a*b+(1-a)*(1-b)
    return dict(n=n, agreement=round(observed,4),
                kappa=round((observed-expected)/(1-expected),4) if expected<1 else None)


def compare(path):
    key=read(KEY)
    ratings=read(path)["ratings"]
    if set(key)!=set(ratings):
        raise ValueError("Complete this exact review set before comparing")
    rows=[]
    for uid, record in key.items():
        vote=ratings[uid]
        if vote["vote"] not in RATINGS or vote.get("category","") not in CATEGORIES:
            raise ValueError("Invalid label")
        rows.append(dict(id=uid, **record, human=vote["vote"], category=vote.get("category","")))
    result={}
    for group in ["all"]+sorted({r["group"] for r in rows}):
        selected=[r for r in rows if group=="all" or r["group"]==group]
        valid=[r for r in selected if r["human"]!="unsure"]
        result[group]={"votes":dict(Counter(r["human"] for r in selected))}
        for ref in ("machine","judge"):
            result[group][ref]=agreement([(r["human"]=="accept",r[ref]) for r in valid if r[ref] is not None])
    write_csv(OUT/"reviewed.csv",rows)
    (OUT/"agreement.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
    print("Descriptive only. Deliberately enriched for disagreements. Unsure votes excluded from binary pairs.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--compare",type=Path)
    args=parser.parse_args()
    if args.compare:
        compare(args.compare)
    else:
        build()
