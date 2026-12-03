"""Threaded standard-library development server for offline/local operation.

Production deployments use uvicorn. This fallback exists so `python main.py`
works in environments where optional packages are unavailable; it is not a
recommended internet-facing server.
"""
from __future__ import annotations

import asyncio
import logging
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

logger = logging.getLogger("shiva.devserver")


class ASGIRequestHandler(BaseHTTPRequestHandler):
    server_version = "SHIVADev/1.0"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    @property
    def application(self):
        return self.server.application  # type: ignore[attr-defined]

    def _handle(self, method: str) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        raw_headers = []
        for key, value in self.headers.items():
            raw_headers.append((key.lower().encode("latin-1"), value.encode("latin-1")))
        length = 0
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_error(400, "Invalid content length")
            return
        body = self.rfile.read(length) if length else b""
        client = self.client_address[0] if self.client_address else "127.0.0.1"
        scope: dict[str, Any] = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method,
            "scheme": self.headers.get("X-Forwarded-Proto", "http").split(",")[0].strip() or "http",
            "path": urllib.parse.unquote(parsed.path) or "/",
            "raw_path": parsed.path.encode("latin-1"),
            "query_string": parsed.query.encode("latin-1"),
            "root_path": "",
            "headers": raw_headers,
            "client": (client, 0),
            "server": (self.headers.get("Host", "localhost"), self.server.server_address[1]),
        }
        response_status = 500
        response_headers: list[tuple[bytes, bytes]] = []
        response_chunks: list[bytes] = []
        sent = False

        async def receive():
            nonlocal sent
            if sent:
                return {"type": "http.disconnect"}
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        async def send(message: dict[str, Any]) -> None:
            nonlocal response_status, response_headers
            if message["type"] == "http.response.start":
                response_status = message["status"]
                response_headers = message.get("headers", [])
            elif message["type"] == "http.response.body":
                response_chunks.append(message.get("body", b""))

        try:
            asyncio.run(self.application(scope, receive, send))
        except Exception:
            logger.exception("Development request failed")
            response_status = 500
            response_headers = [(b"content-type", b"text/plain; charset=utf-8")]
            response_chunks = [b"Internal server error"]

        self.send_response(response_status)
        for key, value in response_headers:
            if key.lower() in {b"server", b"date"}:
                continue
            self.send_header(key.decode("latin-1"), value.decode("latin-1"))
        self.end_headers()
        if method != "HEAD":
            self.wfile.write(b"".join(response_chunks))

    def do_GET(self):
        self._handle("GET")

    def do_HEAD(self):
        self._handle("HEAD")

    def do_POST(self):
        self._handle("POST")

    def log_message(self, fmt: str, *args) -> None:
        logger.info("%s - %s", self.client_address[0], fmt % args)


class DevServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, application):
        self.application = application
        super().__init__(address, ASGIRequestHandler)


def run(application, host: str = "0.0.0.0", port: int = 8000) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    server = DevServer((host, port), application)
    logger.info("SHIVA development server listening on http://%s:%s", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
