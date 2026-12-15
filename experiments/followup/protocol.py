"""Cumulative ablations on the frozen V2 prompt. No changes to the original runner."""
import copy
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(EXP / "harness"))
import tools

# Load the historical checker under a distinct name even in mixed test sessions.
_spec = importlib.util.spec_from_file_location("frozen_delivery", tools.CHECKER_PATH)
check_delivery = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_delivery)

VARIANTS = ("bare", "skill-v1", "skill-v2", "v3a", "v3b", "v3c", "typed-bare", "typed-v1")
RULE = {
    "type": "object",
    "required": ["id", "strength", "check"],
    "properties": {
        "id": {"type": "string", "minLength": 1, "description": "Stable obligation ID"},
        "strength": {"type": "string", "enum": ["required", "suggested", "bonus"]},
        "applies_if": {"type": "object", "description": "Optional equality conditions on known scope keys, e.g. section. Omit for universal rules."},
        "check": {"type": "object", "required": ["type", "path"],
                  "properties": {
                      "type": {"type": "string", "enum": ["file_exists", "zip_entry"],
                               "description": "file_exists checks a separate file under workdir. zip_entry matches the exact path inside the ZIP."},
                      "path": {"type": "string", "minLength": 1, "description": "Relative path to the required file or entry."}}},
        "evidence": {"type": "object", "properties": {
            "source_id": {"type": "string"}, "quote": {"type": "string"}, "location": {"type": "string"}}}
    }
}
STOP = """Once each applicable requirement has evidence or a specific unresolved reason, return the requested JSON. Do not re-check an unchanged artifact to resolve conflicting instructions or unavailable facts. Report unresolved obligations as UNKNOWN. Missing suggestions and bonuses are advisory. A confirmed missing required item still blocks."""


def schemas(condition):
    result = copy.deepcopy(tools.TOOL_SCHEMAS)
    if condition.startswith(("v3", "typed-")):
        properties = result[-1]["function"]["parameters"]["properties"]
        properties["rules"].update(minItems=1, items=RULE)
    return result


def rule_status(args):
    """Mirror the CLI rule shape check, separate from outcome or scope."""
    try:
        rules = args["rules"]
        if isinstance(rules, dict):
            rules = rules.get("rules", rules)
        if isinstance(rules, dict):
            rules = [rules]
        if not isinstance(rules, list) or not rules:
            return "empty"
        for index, rule in enumerate(rules):
            check_delivery.validate_rule(rule, index)
    except (ValueError, KeyError, TypeError) as exc:
        return str(exc)
    return "valid"


def key(name, args):
    return name + "|" + json.dumps(args, sort_keys=True, ensure_ascii=False)


def confined(root, args):
    """Resolve every file_exists relative to the disposable workspace."""
    workspace = Path(root).resolve()
    folder = tools._inside(workspace, args.get("workdir") or ".")
    rules = args.get("rules", [])
    if isinstance(rules, dict):
        rules = rules.get("rules", rules)
    if isinstance(rules, dict):
        rules = [rules]
    if isinstance(rules, list):
        for rule in rules:
            if not isinstance(rule, dict):
                continue
            check = rule.get("check")
            if isinstance(check, dict) and check.get("type") == "file_exists":
                tools._inside(folder, check.get("path"))
    return {**args, "workdir": folder.relative_to(workspace).as_posix()}


class Session:
    def __init__(self, workspace, condition):
        self.root = workspace
        self.condition = condition
        self.cache = {}

    def call(self, name, args):
        identifier = key(name, args)
        if self.condition in ("v3b", "v3c") and identifier in self.cache:
            return "Unchanged input. Reusing the previous observation. Do not repeat this request.\n" + self.cache[identifier], True
        try:
            if name == "run_checker":
                args = confined(self.root, args)
            text = tools.run_tool_call(self.root, name, args)
        except (TypeError, ValueError, OSError):
            text = "Tool error: invalid relative path or arguments"
        for path in [str(self.root), str(self.root.resolve())]:
            text = text.replace(path.replace("\\", "\\\\"), "workspace").replace(path, "workspace")
        self.cache[identifier] = text[:3850]
        return self.cache[identifier], False
