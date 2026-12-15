"""Rebuild and verify aggregate statistics using shared trial-level CSV files only."""
import csv
from collections import Counter, defaultdict
from statistics import mean
from pathlib import Path
from metrics import paired, summarize

PUBLISHED = Path(__file__).resolve().parent / "tables"

# The audit uses assertions for invariants. Fail closed in optimized Python.
if not __debug__:
    raise RuntimeError("Run this checker without -O or PYTHONOPTIMIZE.")


def rows(name):
    with (PUBLISHED/(name+".csv")).open(encoding="utf-8",newline="") as src:
        return list(csv.DictReader(src))


def trials(name):
    text={"task","condition","expected","verdict","failure"}
    return [{k: (v if k in text or v=="" else float(v) if k=="seconds" else int(v))
             for k,v in row.items()} for row in rows(name+"trials")]


def verify():
    layout = {
        "": ("h", 24, ("bare", "skill-v1", "skill-v2")),
        "dev-": ("d", 4, ("skill-v2", "v3a", "v3b", "v3c")),
        "replay-": ("h", 24, ("v3a", "v3b", "v3c")),
        "transfer-": ("t", 20, ("skill-v2", "v3a")),
        "extension-": ("t", 20, ("typed-bare", "typed-v1", "v3a")),
    }
    unique={}
    token_count=0
    for name, count, comparisons in [
        ("",144,[(0,1),(1,2),(0,2)]),
        ("dev-",32,[(0,1),(1,2),(2,3)]),
        ("replay-",144,[(0,1),(1,2)]),
        ("transfer-",80,[(0,1)]),
        ("extension-",120,[(0,1),(1,2),(0,2)])]:
        data=trials(name)
        assert len(data)==count
        keys=set()
        for r in data:
            k=r["task"],r["condition"],r["repeat"]
            assert k not in keys
            keys.add(k)
            if k in unique:
                assert name=="extension-" and k[1]=="v3a" and unique[k]==r
            elif name:
                token_count+=r["tokens"]
            unique[k]=r
            assert r["tokens"]==r["prompt"]+r["completion"]
        prefix, size, conditions = layout[name]
        expected_keys = {(f"{prefix}{n:02d}", c, r)
                         for n in range(1, size+1) for c in conditions for r in (0, 1)}
        assert keys == expected_keys, (name, "missing or unexpected task keys")
        if name == "":
            frequency = Counter((r["condition"], r["failure"] or "success") for r in data)
            assert rows("failures") == [
                dict(condition=c, first_failure=f, n=str(n))
                for (c, f), n in sorted(frequency.items())]
        actual=summarize(data)
        names=[r["condition"] for r in actual]
        expected=rows(name+"summary")
        assert len(actual)==len(expected)
        for a,e in zip(actual,expected):
            assert a["condition"]==e["condition"]
            for k,v in a.items():
                if k!="condition":
                    assert abs(float(e[k])-v)<1e-5,(name,k,v,e[k])
        contrasts=[paired(data,names[i],names[j]) for i,j in comparisons]
        assert rows(name+"paired")==[{k:str(v) for k,v in row.items()} for row in contrasts]
        print(name or "original",len(keys),"rows, summary and paired intervals verified")
    assert len(unique) == 480
    meter=rows("first-request")
    assert len(meter)==144 and {r["model"] for r in meter}=={"deepseek-flash"}
    by_input=defaultdict(dict)
    for r in meter:
        by_input[r["task"],r["repeat"]][r["condition"]]=int(r["prompt"])
    assert set(by_input) == {(f"h{i:02d}", str(r)) for i in range(1, 25) for r in (0, 1)}
    assert all(set(values) == set(layout[""][2]) for values in by_input.values())
    assert all((r["skill-v1"]-r["bare"],r["skill-v2"]-r["bare"])==(783,921)
               for r in by_input.values())
    metered=sum(int(r["prompt"])+int(r["completion"]) for r in meter)
    assert token_count+metered==4733665
    print(len(unique),"unique task runs across both studies")
    judged=0
    for group,count,valid,agree in (("remaining",96,85,70),("transfer",80,70,64)):
        dataset=rows("judge-"+group)
        real=[x for x in dataset if x["kind"]=="model"]
        assert len(dataset)==count and len(real)==valid
        assert len(set((r['task'],r['condition'],r['repeat']) for r in dataset))==count
        assert sum(x['success']==x['judge'] for x in real)==agree
        batches = (("h", 9, 24, layout[""][2]) if group == "remaining"
                   else ("t", 1, 20, layout["transfer-"][2]))
        prefix, first, last, conditions = batches
        expected = {(f"{prefix}{n:02d}", c, r) for n in range(first, last+1)
                    for c in conditions for r in (0, 1)}
        assert {(x["task"], x["condition"], int(x["repeat"])) for x in dataset} == expected
        for x in dataset:
            source = unique[x["task"], x["condition"], int(x["repeat"])]
            assert int(x["success"]) == source["success"]
            assert x["kind"] == ("no answer" if source["verdict"] == "none" else "model")
        judged+=sum(int(x["tokens"]) for x in dataset)
    assert token_count+metered+judged==4852764
    print("New usage",token_count,"trial tokens +",metered,"meter tokens +",judged,"judge tokens =",token_count+metered+judged)


if __name__=="__main__":
    verify()
