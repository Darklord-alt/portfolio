"""A small web server for the Approval Desk. Only Python's built-in tools, nothing to install.

Run it:  python -m desk.server      then open http://127.0.0.1:8000
It listens on this computer only.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from desk.desk import Desk

HOST, PORT = "127.0.0.1", 8000
PAGE = Path(__file__).with_name("index.html")
desk = Desk()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json", filename=None):
        data = body if isinstance(body, bytes) else json.dumps(body, indent=2 if filename else None).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return {}
        return data if isinstance(data, dict) else {}

    def do_GET(self):
        if self.path == "/api/state":
            self._send(200, desk.state())
        elif self.path == "/api/audit":
            self._send(200, desk.audit.report())
        elif self.path == "/api/audit/download":
            self._send(200, desk.audit.report(), filename="approval-desk-audit-report.json")
        elif self.path in ("/", "/index.html") and PAGE.exists():
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        body = self._read_json()
        if self.path == "/api/chat":
            customer_id = body.get("customer_id") or None
            job = desk.submit(str(body.get("message", "")), customer_id)
            self._send(200, {"job": job.id})
        elif self.path == "/api/decide":
            by = str(body.get("by", "")).strip()[:60]
            ok = desk.decide(int(body.get("id", 0)), bool(body.get("approve")), by or "manager")
            self._send(200 if ok else 409, {"ok": ok})
        elif self.path == "/api/audit/verify":
            self._send(200, desk.audit.verify(body))
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    print(f"Approval Desk running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
