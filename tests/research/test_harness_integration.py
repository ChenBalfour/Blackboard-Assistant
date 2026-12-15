"""Integration test: the full harness path against a local mock of the
OpenAI-compatible chat-completions API (no real API key needed).

The mock returns two tool calls (list_dir, list_zip) and then the perfect
d01 finding list, exercising tool-call threading, usage accumulation and the
final-answer parse. The run is then scored against the frozen d01 answer key.
"""

import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HARNESS = ROOT / "experiments" / "harness" / "run_condition.py"
SCORER = ROOT / "experiments" / "rubric" / "score.py"

PERFECT = {
    "coverage": "brief.md, notice.md, submission.zip",
    "findings": [
        {"requirement": "Submit report.pdf at the ZIP root (brief Section 2)",
         "source": "brief", "status": "PASS",
         "evidence": "report.pdf present in submission.zip", "action": ""},
        {"requirement": "Section B must add predictions.csv at the ZIP root (notice 02)",
         "source": "notice-02", "status": "FAIL",
         "evidence": "predictions.csv missing from the ZIP", "action": "Add it and re-check"},
    ],
    "verdict": "fail",
    "blocking": ["predictions.csv missing"],
    "advisory": [],
}

requests_seen = []


class MockHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length))
        requests_seen.append(payload)
        n = len(requests_seen)
        if n == 1:
            message = {"role": "assistant", "content": None,
                       "tool_calls": [{"id": "call-1", "type": "function",
                                       "function": {"name": "list_dir",
                                                    "arguments": json.dumps({"path": "."})}}]}
        elif n == 2:
            message = {"role": "assistant", "content": None,
                       "tool_calls": [{"id": "call-2", "type": "function",
                                       "function": {"name": "list_zip",
                                                    "arguments": json.dumps({"path": "submission.zip"})}}]}
        else:
            message = {"role": "assistant", "content": json.dumps(PERFECT),
                       "tool_calls": None}
        body = {"choices": [{"message": message, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 10,
                          "total_tokens": 110}}
        data = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class HarnessIntegrationTests(unittest.TestCase):
    def test_tool_calls_and_scoring_end_to_end(self):
        requests_seen.clear()
        server = HTTPServer(("127.0.0.1", 0), MockHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.shutdown)
        import tempfile
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch) / "run"
            env = dict(os.environ)
            env["DEEPSEEK_BASE_URL"] = f"http://127.0.0.1:{server.server_address[1]}"
            env["DEEPSEEK_API_KEY"] = "fake-key-for-mock"
            result = subprocess.run(
                [sys.executable, "-B", str(HARNESS), "--condition", "bare",
                 "--tasks", str(ROOT / "experiments" / "tasks" / "dev"),
                 "--out", str(out), "--model", "mock-model", "--seed", "7"],
                env=env, capture_output=True, timeout=120, text=True,
                encoding="utf-8", errors="replace")
            self.assertEqual(result.returncode, 0, result.stderr)

            first = requests_seen[0]
            self.assertEqual(first["model"], "mock-model")
            self.assertEqual(first["seed"], 7)
            self.assertEqual(first["response_format"], {"type": "json_object"})
            self.assertEqual(first["tool_choice"], "auto")
            self.assertEqual([t["function"]["name"] for t in first["tools"]],
                             ["list_dir", "read_file", "list_zip", "run_checker"])
            roles_second = [m["role"] for m in requests_seen[1]["messages"]]
            self.assertIn("tool", roles_second)

            log = json.loads((out / "d01.json").read_text(encoding="utf-8"))
            self.assertEqual(log["steps"], 3)
            self.assertEqual([c["name"] for c in log["tool_calls"]],
                             ["list_dir", "list_zip"])
            self.assertEqual(log["usage"]["prompt_tokens"], 300)
            self.assertEqual(log["usage"]["completion_tokens"], 30)

            scored = subprocess.run(
                [sys.executable, "-B", str(SCORER), "--run", str(out), "--out", str(out.parent / "table")],
                capture_output=True, timeout=60, text=True, encoding="utf-8",
                errors="replace")
            self.assertEqual(scored.returncode, 0, scored.stderr)
            score = json.loads((out / "scores" / "d01.json").read_text(encoding="utf-8"))
            self.assertTrue(score["success"], score)


if __name__ == "__main__":
    unittest.main()
