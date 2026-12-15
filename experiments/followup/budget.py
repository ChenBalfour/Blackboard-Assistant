"""Fail-closed project-wide token reservations for the approved DeepSeek follow-up."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import ssl
import threading
import time
import urllib.request
import urllib.error
import uuid

CAP = 5_000_000
MAX_OUTPUT = 4096
BASE = Path(__file__).resolve().parents[2] / "private" / "deepseek-followup"
URL = "https://api.deepseek.com/chat/completions"


class StopBudget(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


class Ledger:
    def __init__(self, root=BASE, cap=CAP):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "usage.jsonl"
        self.lock = threading.Lock()
        self.limit = min(cap, CAP)
        self.calls = {}
        if self.path.exists():
            for line in self.path.read_text("utf-8").splitlines():
                row = json.loads(line)
                self.calls[row["id"]] = row
        self.total = sum(r["tokens"] for r in self.calls.values())

    @contextmanager
    def exclusive(self):
        path = self.root / "active.lock"
        with path.open("x") as f:
            f.write(str(os.getpid()))
        try:
            yield
        finally:
            path.unlink()

    def record(self, row):
        with self.path.open("a", encoding="utf-8") as out:
            out.write(json.dumps(row, separators=(",", ":")) + "\n")
            out.flush()
            os.fsync(out.fileno())
        self.total += row["tokens"] - self.calls.get(row["id"], {}).get("tokens", 0)
        self.calls[row["id"]] = row

    def reserve(self, size, tag):
        with self.lock:
            # UTF-8 bytes overestimate prompt token count. Include chat framing
            # and completion headroom, even if transport fails after dispatch.
            charge = 2 * size + 12288 + MAX_OUTPUT
            if self.total + charge > self.limit:
                raise StopBudget("Request would exceed reserved budget")
            request_id = uuid.uuid4().hex
            self.record(dict(id=request_id, tag=tag, tokens=charge, state="reserved"))
            return request_id

    def settle(self, request_id, usage):
        with self.lock:
            row = self.calls[request_id]
            actual = usage["total_tokens"]
            if not (0 < actual <= row["tokens"]) or actual != usage["prompt_tokens"] + usage["completion_tokens"]:
                raise StopBudget("Unexpected usage. Reservation retained.")
            self.record(dict(row, tokens=actual, state="settled"))

    def stats(self):
        settled = [x for x in self.calls.values() if x["state"] == "settled"]
        charge = sum(x["tokens"] for x in settled)
        return dict(confirmed=charge, outstanding=self.total-charge, accounted=self.total,
                    calls=len(self.calls), cap=self.limit)


def request(payload, tag, ledger, api_key, output_limit=MAX_OUTPUT):
    if not api_key:
        raise RuntimeError("No configured key")
    if not 1 <= output_limit <= MAX_OUTPUT:
        raise ValueError("Invalid output cap")
    data = json.dumps({**payload, "max_tokens": output_limit}, ensure_ascii=False).encode("utf-8")
    context = ssl.create_default_context()
    try:
        import certifi
        context.load_verify_locations(certifi.where())
    except ImportError:
        pass
    client = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=context))
    msg = urllib.request.Request(URL, data=data, headers={
        "Content-Type": "application/json", "Authorization": "Bearer " + api_key})
    ident = ledger.reserve(len(data), tag)
    try:
        with client.open(msg, timeout=100) as response:
            result = json.load(response)
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"API HTTP {err.code}. Reservation retained.") from None
    except (OSError, ValueError) as err:
        raise RuntimeError("Network/API error: " + type(err).__name__) from None
    ledger.settle(ident, result["usage"])
    return result
