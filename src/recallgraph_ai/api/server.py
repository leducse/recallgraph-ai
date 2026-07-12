from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from recallgraph_ai.api.contracts import RequestContext
from recallgraph_ai.api.service import RecallGraphApiService
from recallgraph_ai.cli import build_demo_workflow


class RecallGraphRequestHandler(BaseHTTPRequestHandler):
    service = RecallGraphApiService(build_demo_workflow())

    def do_GET(self) -> None:
        self._send(self.service.handle("GET", self.path, context=self._context()))

    def do_POST(self) -> None:
        content_length = int(self.headers.get("content-length", "0"))
        body = self.rfile.read(content_length)
        self._send(self.service.handle("POST", self.path, body, context=self._context()))

    def log_message(self, format: str, *args) -> None:
        return

    def _send(self, response) -> None:
        if isinstance(response.body, str):
            payload = response.body.encode("utf-8")
            content_type = response.headers.get("content-type", "text/plain; charset=utf-8")
        else:
            payload = json.dumps(response.body, indent=2).encode("utf-8")
            content_type = response.headers.get("content-type", "application/json")
        self.send_response(response.status_code)
        self.send_header("content-type", content_type)
        self.send_header("content-length", str(len(payload)))
        for name, value in response.headers.items():
            if name.lower() in {"content-type", "content-length"}:
                continue
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(payload)

    def _context(self) -> RequestContext:
        client_id = self.headers.get("x-client-id") or self.client_address[0]
        request_id = self.headers.get("x-request-id")
        return RequestContext(client_id=client_id, request_id=request_id)


def run_server(host: str = "127.0.0.1", port: int = 8088) -> None:
    server = ThreadingHTTPServer((host, port), RecallGraphRequestHandler)
    print(f"RecallGraph AI API listening at http://{host}:{port}")
    print("Try: curl http://127.0.0.1:8088/health")
    print(f"Workbench: http://{host}:{port}/workbench")
    server.serve_forever()
