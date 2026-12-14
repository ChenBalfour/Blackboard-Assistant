"""Tool environment for the DeliverMate A9 experiment.

Every condition (bare / skill-v1 / skill-v2) receives the same four tools.
All file access is confined to the per-task workspace; there is no shell.
"""

import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

READ_CAP = 20000
LIST_CAP = 200
ZIP_CAP = 300
# file path: parents[0]=harness, parents[1]=experiments, parents[2]=repo root
CHECKER_PATH = Path(__file__).resolve().parents[2] / "skills" / "delivermate" / "scripts" / "check_delivery.py"


def _inside(root: Path, rel: str) -> Path:
    """Resolve rel against root and refuse paths outside it."""
    if rel is None or not isinstance(rel, str) or not rel.strip():
        raise ValueError("path is required")
    raw = Path(rel)
    if raw.is_absolute() or raw.drive:
        raise ValueError(f"absolute paths are not allowed: {rel!r}")
    candidate = (root / raw).resolve()
    base = root.resolve()
    if candidate != base and base not in candidate.parents:
        raise ValueError(f"path escapes the workspace: {rel!r}")
    return candidate


def tool_list_dir(root: Path, rel: str) -> str:
    path = _inside(root, rel)
    if not path.exists():
        return f"path does not exist: {rel}"
    if not path.is_dir():
        return f"not a directory: {rel}"
    lines = []
    for item in sorted(path.rglob("*")):
        depth = len(item.relative_to(path).parts)
        if depth > 3:
            continue
        suffix = "/" if item.is_dir() else ""
        lines.append(item.relative_to(path).as_posix() + suffix)
        if len(lines) >= LIST_CAP:
            lines.append("... (listing truncated)")
            break
    return "\n".join(lines) if lines else "(empty directory)"


def tool_read_file(root: Path, rel: str) -> str:
    path = _inside(root, rel)
    if not path.exists():
        return f"path does not exist: {rel}"
    if not path.is_file():
        return f"not a file: {rel}"
    try:
        data = path.read_bytes()
    except OSError as error:
        return f"cannot read {rel}: {error}"
    if b"\x00" in data[:8192]:
        return f"binary file, {len(data)} bytes; use list_zip for archives"
    text = data.decode("utf-8", errors="replace")
    if len(text) > READ_CAP:
        text = text[:READ_CAP] + f"\n... (truncated, {len(data)} bytes total)"
    return text


def tool_list_zip(root: Path, rel: str) -> str:
    path = _inside(root, rel)
    if not path.is_file():
        return f"zip not found: {rel}"
    try:
        with zipfile.ZipFile(path) as archive:
            infos = archive.infolist()
            entries = [f"{info.filename}  ({info.file_size} bytes)" for info in infos]
            if len(entries) > ZIP_CAP:
                entries = entries[:ZIP_CAP] + ["... (listing truncated)"]
            return "\n".join(entries) if entries else "(empty archive)"
    except (OSError, zipfile.BadZipFile) as error:
        return f"cannot read zip {rel}: {error}"


def tool_run_checker(root: Path, rules, target: str, scope=None, workdir=None) -> str:
    """Run check_delivery.py on the target with a caller-supplied rule list."""
    if not isinstance(rules, (list, dict)) or (isinstance(rules, list) and not rules):
        raise ValueError("rules must be a non-empty rule object or array of rule objects")
    target_path = _inside(root, target)
    with tempfile.TemporaryDirectory() as scratch:
        rules_file = Path(scratch) / "rules.json"
        rules_file.write_text(json.dumps(rules, ensure_ascii=False), encoding="utf-8")
        command = [sys.executable, "-B", str(CHECKER_PATH),
                   "--rules", str(rules_file), "--target", str(target_path)]
        if scope:
            if not isinstance(scope, dict):
                raise ValueError("scope must be an object")
            for key, value in scope.items():
                command += ["--scope", f"{key}={value}"]
        if workdir:
            command += ["--workdir", str(_inside(root, workdir))]
        try:
            result = subprocess.run(command, capture_output=True, timeout=30, text=True,
                                    encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return json.dumps({"status": "error", "reason": "checker timed out"})
        output = result.stdout.strip() or result.stderr.strip()
        return f"exit {result.returncode}\n{output}"


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "List files inside a workspace directory (relative path).",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file in the workspace (relative path).",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_zip",
            "description": "List the entries of a ZIP file in the workspace without executing anything.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_checker",
            "description": "Run the delivery checker on a target with a caller-supplied rule list and optional scope; returns per-rule PASS/FAIL/UNKNOWN/N/A.",
            "parameters": {
                "type": "object",
                "properties": {
                    "rules": {"type": "array", "items": {"type": "object"}},
                    "target": {"type": "string"},
                    "scope": {"type": "object"},
                    "workdir": {"type": "string"},
                },
                "required": ["rules", "target"],
            },
        },
    },
]

TOOL_IMPL = {
    "list_dir": tool_list_dir,
    "read_file": tool_read_file,
    "list_zip": tool_list_zip,
    "run_checker": tool_run_checker,
}


def run_tool_call(root: Path, name: str, arguments: dict) -> str:
    if name not in TOOL_IMPL:
        return f"unknown tool: {name}"
    try:
        if name == "run_checker":
            return TOOL_IMPL[name](root, arguments.get("rules"), arguments.get("target"),
                                   arguments.get("scope"), arguments.get("workdir"))
        return TOOL_IMPL[name](root, arguments.get("path"))
    except (ValueError, TypeError) as error:
        return f"tool error: {error}"
    except Exception as error:  # pragma: no cover - defensive boundary
        return f"tool error: {type(error).__name__}: {error}"
