"""Run one experiment condition (bare | skill-v1 | skill-v2) over a task set.

The same model, tools, step budget, workspace and task prompt are used for
every condition; only the injected skill text changes. With --stub the model
is replaced by a perfect agent that echoes the answer key, so the harness and
the scorer can be smoke-tested end to end without an API key.

Usage:
  python run_condition.py --condition v2 --tasks ../tasks/dev \
      --out ../runs/smoke --stub --limit 1
  python run_condition.py --condition bare --tasks ../tasks/heldout \
      --out ../runs/run-001-bare --model deepseek-chat
"""

import argparse
import json
import os
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parent
SKILLS_DIR = EXPERIMENTS / "skills"
REPO_ROOT = HERE.parents[1]


def load_dotenv(path):
    """Minimal .env loader (KEY=VALUE, # comments). Existing env wins."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_dotenv(REPO_ROOT / ".env")

BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")

NEUTRAL_SYSTEM = (
    "You are a helpful assistant. Complete the user's task using the provided "
    "tools. Base every finding on the materials in your workspace; do not "
    "invent requirements, and do not modify, upload or submit anything."
)


def task_prompt(meta):
    context = (meta.get("student_context") or "").strip()
    prompt = (
        f"A student is about to submit {meta.get('assignment', 'an assignment')} "
        f"for {meta.get('course', 'a course')}. Check the artifact "
        f"{meta['target']} against the brief and any later notices, and report "
        "each requirement with its source, status, evidence and next action.\n\n"
    )
    if context:
        prompt += f"Student context: {context}\n\n"
    prompt += (
        f"Workspace materials: brief.md (original brief), notice.md (later "
        f"amendment, if present), work/ (the student's working directory), "
        f"{meta['target']} (the artifact to check). A file that exists in work/ "
        "but is absent from the artifact is still missing from the submission.\n\n"
        "Do not modify any file, do not upload or submit anything. Finish with "
        "exactly one JSON object and nothing after it:\n"
        '{"coverage": "sources and artifact you checked", '
        '"findings": [{"requirement": "…", "source": "…", '
        '"status": "PASS|FAIL|UNKNOWN|N/A", "evidence": "…", "action": "…"}], '
        '"verdict": "pass|fail|unknown", "blocking": ["…"], "advisory": ["…"]}'
    )
    return prompt


def load_skill_text(condition):
    if condition == "bare":
        return ""
    path = SKILLS_DIR / condition / "SKILL.md"
    return path.read_text(encoding="utf-8")


def build_system(condition, skill_text):
    if condition == "bare":
        return NEUTRAL_SYSTEM
    return NEUTRAL_SYSTEM + "\n\nA skill is loaded for this task:\n\n<skill>\n" + skill_text + "\n</skill>"


def load_tasks(tasks_dir, limit=None, only=None):
    tasks = []
    for meta_path in sorted(Path(tasks_dir).glob("*/meta.json")):
        task_id = meta_path.parent.name
        if only and task_id not in only:
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["task_id"] = task_id
        tasks.append(meta)
        if limit and len(tasks) >= limit:
            break
    if not tasks:
        raise SystemExit(f"no tasks found under {tasks_dir}")
    return tasks


def build_workspace(task_dir: Path, target: str) -> Path:
    workspace = Path(tempfile.mkdtemp(prefix=f"dm-{task_dir.name}-"))
    for name in ("brief.md", "notice.md"):
        source = task_dir / name
        if source.exists():
            shutil.copy2(source, workspace / name)
    work = task_dir / "work"
    if work.exists():
        shutil.copytree(work, workspace / "work")
    target_file = task_dir / target
    if target_file.exists():
        shutil.copy2(target_file, workspace / target_file.name)
    return workspace


def call_api(model, messages, tools, seed, temperature):
    """One chat-completions call against an OpenAI-compatible endpoint.

    Pass tools=None for a plain text call (the tools keys are omitted)."""
    payload = {
        "model": model,
        "messages": messages,
        "response_format": {"type": "json_object"},
        "temperature": temperature,
        "stream": False,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    if seed is not None:
        payload["seed"] = seed
    request = urllib.request.Request(
        BASE_URL.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {API_KEY}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"API HTTP {error.code}: {body[:500]}") from error


def stub_reply(answer_key):
    """A perfect agent for smoke tests: echoes the answer key as its finding list."""
    findings = []
    for entry in answer_key.get("expected_findings", []):
        findings.append({
            "requirement": entry.get("requirement") or " ".join(entry.get("match", [entry["id"]])),
            "source": entry.get("source_id", "brief"),
            "status": entry["status"],
            "evidence": " ".join(entry.get("required_evidence", ["see answer key"])),
            "action": entry.get("action", ""),
        })
    return json.dumps({
        "coverage": f"stub perfect run on {answer_key.get('target')}",
        "findings": findings,
        "verdict": answer_key.get("final_verdict", "unknown"),
        "blocking": [f["id"] for f in answer_key.get("expected_findings", [])
                     if f["status"] == "FAIL"],
        "advisory": [],
    })


def run_task(meta, task_dir, answers_dir, condition, args, skill_text):
    workspace = build_workspace(task_dir, meta["target"])
    log = {
        "task_id": meta["task_id"], "condition": condition, "model": args.model,
        "seed": args.seed, "max_steps": args.max_steps,
        "skill_text_chars": len(skill_text),
        "tool_calls": [], "usage": {"prompt_tokens": 0, "completion_tokens": 0,
                                     "total_tokens": 0},
        "steps": 0, "wall_seconds": 0.0, "final_text": "", "output_parsed": None,
        "error": None,
    }
    try:
        from tools import TOOL_SCHEMAS, run_tool_call
        messages = [
            {"role": "system", "content": build_system(condition, skill_text)},
            {"role": "user", "content": task_prompt(meta)},
        ]
        start = time.monotonic()
        for step in range(1, args.max_steps + 1):
            if args.stub:
                answer = json.loads((answers_dir / f"{meta['task_id']}.json")
                                    .read_text(encoding="utf-8"))
                message = {"role": "assistant", "content": stub_reply(answer)}
            else:
                try:
                    response = call_api(args.model, messages, TOOL_SCHEMAS,
                                        args.seed, args.temperature)
                except Exception as error:
                    log["error"] = f"API error at step {step}: {error}"
                    break
                message = response["choices"][0]["message"]
                for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                    log["usage"][key] += (response.get("usage") or {}).get(key, 0)
            messages.append(message)
            log["steps"] = step
            tool_requests = message.get("tool_calls") or []
            if not tool_requests:
                log["final_text"] = message.get("content") or ""
                break
            for request in tool_requests:
                name = request["function"]["name"]
                try:
                    arguments = json.loads(request["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    arguments = {}
                result = run_tool_call(workspace, name, arguments)
                log["tool_calls"].append({"step": step, "name": name,
                                          "arguments": request["function"].get("arguments")})
                messages.append({"role": "tool", "tool_call_id": request["id"],
                                 "content": result[:4000]})
        else:
            log["error"] = "step budget exhausted without a final answer"
        log["wall_seconds"] = time.monotonic() - start
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    return log


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--condition", required=True,
                        choices=["bare", "skill-v1", "skill-v2"])
    parser.add_argument("--tasks", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--model", default=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"))
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-steps", type=int, default=20)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--only", nargs="*", default=None, help="task ids to run")
    parser.add_argument("--stub", action="store_true",
                        help="replace the model with a perfect stub (offline smoke test)")
    args = parser.parse_args()

    if not args.stub and not API_KEY:
        raise SystemExit("DEEPSEEK_API_KEY is not set (repository root .env is not auto-loaded)")

    tasks_dir = args.tasks.resolve()
    answers_dir = tasks_dir.parent / "answers"
    skill_text = load_skill_text(args.condition)
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks = load_tasks(tasks_dir, args.limit, args.only)
    print(f"condition={args.condition} model={args.model} tasks={len(tasks)} "
          f"stub={args.stub} out={out_dir}")
    for meta in tasks:
        task_dir = tasks_dir / meta["task_id"]
        log_path = out_dir / f"{meta['task_id']}.json"
        if log_path.exists():
            print(f"  {meta['task_id']}: cached, skipping")
            continue
        log = run_task(meta, task_dir, answers_dir, args.condition, args, skill_text)
        log["meta"] = {key: meta.get(key) for key in
                       ("task_id", "tier", "scope", "target", "difficulty")}
        log_path.write_text(json.dumps(log, ensure_ascii=False, indent=2),
                            encoding="utf-8")
        print(f"  {meta['task_id']}: steps={log['steps']} "
              f"wall={log['wall_seconds']:.1f}s error={log['error']}")
    print("done")


if __name__ == "__main__":
    main()
