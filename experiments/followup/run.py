"""Bounded post-hoc model runs with local, resumable traces and trial hashes."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import random
import shutil
import threading
import time

from protocol import Session, VARIANTS, schemas, EXP, STOP
from budget import Ledger, request, BASE, CAP, StopBudget
import run_condition as original

STEPS = 20
MODEL = "deepseek-chat"
TASKS = {"dev": EXP / "tasks/dev", "replay": EXP / "tasks/heldout",
         "transfer": EXP / "followup/transfer/inputs"}
ABORT = threading.Event()


def fingerprint(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def prompts(variant, meta):
    base = "skill-v2" if variant.startswith("v3") else variant
    base = {"typed-bare": "bare", "typed-v1": "skill-v1"}.get(variant, base)
    system = original.build_system(base, original.load_skill_text(base))
    if variant == "v3c":
        system += "\n\n" + STOP
    return [{"role": "system", "content": system},
            {"role": "user", "content": original.task_prompt(meta)}]


def run_one(job, ledger):
    split, variant, seed, task = job
    taskdir = TASKS[split] / task
    meta = json.loads((taskdir / "meta.json").read_text("utf-8"))
    assert meta["task_id"] == task
    logs = BASE / split / f"s{seed}-{variant}"
    logs.mkdir(parents=True, exist_ok=True)
    output = logs / (task+".json")
    messages = prompts(variant, meta)
    tool_spec = schemas(variant)
    files = {str(f.relative_to(taskdir)): hashlib.sha256(f.read_bytes()).hexdigest()
             for f in sorted(taskdir.rglob("*")) if f.is_file()}
    signature = fingerprint([job, files, messages, tool_spec, MODEL, STEPS])
    if output.exists():
        if json.loads(output.read_text("utf-8"))["signature"] != signature:
            raise RuntimeError("Inputs changed for " + str(job))
        return None
    workspace = original.build_workspace(taskdir, meta["target"])
    session = Session(workspace, variant)
    log = dict(task_id=task, seed=seed, condition=variant, model=MODEL, max_steps=STEPS,
               signature=signature, tool_calls=[], usage={"prompt_tokens":0, "completion_tokens":0, "total_tokens":0},
               error=None, final_text="", steps=0, first_prompt_tokens=None)
    tag = "/".join(map(str, job))
    start = time.monotonic()
    try:
        for step in range(1, STEPS+1):
            if ABORT.is_set():
                return None
            payload = dict(model=MODEL, messages=messages, temperature=0.0, seed=seed, stream=False,
                           response_format={"type": "json_object"})
            if variant == "v3c" and step == STEPS:
                messages.append({"role":"user","content":"This is the final step. Return the JSON now using available evidence. Flag unresolved items."})
            else:
                payload.update(tools=tool_spec, tool_choice="auto")
            response = request(payload, tag + f"/{step}", ledger, original.API_KEY)
            log["steps"] = step
            log["resolved_model"] = response.get("model")
            if step == 1:
                log["first_prompt_tokens"] = response["usage"]["prompt_tokens"]
            for k in log['usage']:
                log['usage'][k] += response["usage"][k]
            message = response["choices"][0]["message"]
            messages.append(message)
            if not message.get("tool_calls"):
                log["final_text"] = message.get("content") or ""
                break
            for call in message["tool_calls"]:
                name = call["function"]["name"]
                raw = call["function"].get("arguments", "{}")
                try:
                    args = json.loads(raw)
                    if not isinstance(args, dict):
                        args = {}
                except (ValueError,TypeError):
                    args = {}
                observation, cached = session.call(name, args)
                log["tool_calls"].append(dict(step=step, name=name, arguments=raw,
                                              cached=cached, observation=observation[:4000]))
                messages.append(dict(role="tool", tool_call_id=call["id"], content=observation[:4000]))
        else:
            log["error"] = "step budget exhausted without a final answer"
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    log["wall_seconds"] = round(time.monotonic()-start, 4)
    tmp = output.with_suffix(".tmp")
    tmp.write_text(json.dumps(log, ensure_ascii=False), encoding="utf-8")
    tmp.replace(output)
    return f"{tag} steps={step} tokens={log['usage']['total_tokens']} model={log['resolved_model']}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=TASKS)
    parser.add_argument("--variants", nargs="+", choices=VARIANTS, required=True)
    parser.add_argument("--seeds", nargs="+", type=int, default=[0,1])
    parser.add_argument("--limit", type=int)
    parser.add_argument("--cap", type=int, default=CAP)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--online", action="store_true")
    args = parser.parse_args()
    assert len(set(args.variants)) == len(args.variants) and len(set(args.seeds)) == len(args.seeds)
    tasks = sorted(p.parent.name for p in TASKS[args.split].glob("*/meta.json"))[:args.limit]
    if not tasks:
        parser.error("No eligible tasks")
    schedule = []
    rng = random.Random(501)
    rng.shuffle(tasks)
    for seed in args.seeds:
        for task in tasks:
            batch = [(args.split, v, seed, task) for v in args.variants]
            rng.shuffle(batch)
            schedule += batch
    ledger = Ledger(cap=args.cap)
    print("planned",len(schedule),"including previously completed trials",ledger.stats(),flush=True)
    if not args.online:
        return
    with ledger.exclusive():
        with ThreadPoolExecutor(max_workers=min(args.workers,8)) as pool:
            futures = [pool.submit(run_one,job,ledger) for job in schedule]
            try:
                for f in as_completed(futures):
                    msg = f.result()
                    if msg:
                        print(msg,flush=True)
            except BaseException:
                ABORT.set()
                for f in futures:
                    f.cancel()
                raise
    print(ledger.stats(),flush=True)


if __name__ == "__main__":
    main()
