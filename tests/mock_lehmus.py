"""A tiny fake /v1/responses server so the wiring can be tested without the University network.

Run:  python tests/mock_lehmus.py
Then set in .env:  LEHMUS_BASE_URL=http://127.0.0.1:8765/v1   LEHMUS_API_KEY=anything
Agents call each of their tools once in order, then echo the last tool result; agents without tools return a canned report.
"""
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

CANNED = {
    "summary": "Mock report.",
    "findings": [
        {"file": "app/auth.py", "line": 4, "category": "security", "severity": "high",
         "title": "Hardcoded secret", "evidence": "SECRET_KEY = ...", "recommendation": "Use env vars"},
    ],
}


ARGS = {
    "list_files": {"directory": "."},
    "read_file": {"path": "app/utils.py", "start_line": 1, "end_line": 20},
    "search_code": {"pattern": "shell=True"},
    "measure_complexity": {"path": "app/payments.py"},
    "security_reviewer": {"request": "review security"},
    "quality_reviewer": {"request": "review quality"},
    "test_reviewer": {"request": "review tests"},
    "report_writer": {"request": "write report"},
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        items = body.get("input", [])
        if isinstance(items, str):
            items = [{"role": "user", "content": items}]
        results = [i for i in items if isinstance(i, dict) and i.get("type") == "function_call_output"]
        tools = body.get("tools", [])
        k = len(results)
        if tools and k < len(tools):
            name = tools[k]["name"]
            output = [{"type": "function_call", "id": f"fc_{k}", "call_id": f"call_{time.time_ns()}",
                       "name": name, "arguments": json.dumps(ARGS.get(name, {})), "status": "completed"}]
        else:
            text = json.dumps(CANNED)
            if results and tools:
                last = results[-1]["output"]
                text = last if isinstance(last, str) else "".join(part.get("text", "") for part in last)
            output = [{"type": "message", "id": "m1", "role": "assistant", "status": "completed",
                       "content": [{"type": "output_text", "text": text, "annotations": []}]}]
        resp = {"id": "resp_1", "object": "response", "created_at": int(time.time()), "status": "completed",
                "model": body.get("model"), "output": output,
                "usage": {"input_tokens": 10, "output_tokens": 10, "total_tokens": 20}}
        data = json.dumps(resp).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    print("Mock Lehmus on http://127.0.0.1:8765/v1")
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
