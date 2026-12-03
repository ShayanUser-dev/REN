"""Minimal ASGI test client using only the standard library."""
from __future__ import annotations

import asyncio
import json
import urllib.parse
import uuid
from dataclasses import dataclass, field
from http.cookies import SimpleCookie
from typing import Any


@dataclass
class ClientResponse:
    status: int
    headers: list[tuple[str, str]]
    body: bytes

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", "replace")

    def header(self, name: str, default: str = "") -> str:
        for key, value in self.headers:
            if key.lower() == name.lower():
                return value
        return default

    def headers_list(self, name: str) -> list[str]:
        return [value for key, value in self.headers if key.lower() == name.lower()]

    @property
    def location(self) -> str:
        return self.header("Location")

    def json(self) -> Any:
        return json.loads(self.text)


@dataclass
class Client:
    application: Any
    host: str = "shiva.test"
    client_ip: str = "203.0.113.10"
    cookies: dict[str, str] = field(default_factory=dict)

    def request(
        self,
        method: str,
        path: str,
        *,
        form: dict[str, Any] | None = None,
        files: list[tuple[str, str, bytes, str]] | None = None,
        headers: dict[str, str] | None = None,
        query: dict[str, Any] | None = None,
    ) -> ClientResponse:
        if query:
            path += ("&" if "?" in path else "?") + urllib.parse.urlencode(query)
        parsed = urllib.parse.urlsplit(path)
        body = b""
        request_headers: dict[str, str] = {"host": self.host, "x-forwarded-for": self.client_ip}
        if headers:
            request_headers.update(headers)
        if form is not None or files is not None:
            form = form or {}
            if method.upper() == "GET":
                body = urllib.parse.urlencode({k: v for k, v in form.items() if not isinstance(v, list)}).encode()
                request_headers["content-type"] = "application/x-www-form-urlencoded"
            elif files:
                boundary = "----shiva-test-" + uuid.uuid4().hex
                chunks: list[bytes] = []
                for key, value in form.items():
                    values = value if isinstance(value, list) else [value]
                    for item in values:
                        chunks.extend(
                            [
                                f"--{boundary}\r\n".encode(),
                                f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode(),
                                str(item).encode("utf-8"),
                                b"\r\n",
                            ]
                        )
                for field_name, filename, data, content_type in files:
                    chunks.extend(
                        [
                            f"--{boundary}\r\n".encode(),
                            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode(),
                            f"Content-Type: {content_type}\r\n\r\n".encode(),
                            data,
                            b"\r\n",
                        ]
                    )
                chunks.append(f"--{boundary}--\r\n".encode())
                body = b"".join(chunks)
                request_headers["content-type"] = f"multipart/form-data; boundary={boundary}"
            else:
                pairs = []
                for key, value in form.items():
                    values = value if isinstance(value, list) else [value]
                    for item in values:
                        pairs.append((key, str(item)))
                body = urllib.parse.urlencode(pairs).encode()
                request_headers["content-type"] = "application/x-www-form-urlencoded"
        if self.cookies:
            request_headers["cookie"] = "; ".join(f"{k}={urllib.parse.quote(v, safe='')}" for k, v in self.cookies.items())
        raw_headers = [(key.lower().encode("latin-1"), value.encode("latin-1")) for key, value in request_headers.items()]
        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "https" if self.host.startswith("https://") else "http",
            "path": urllib.parse.unquote(parsed.path) or "/",
            "raw_path": parsed.path.encode(),
            "query_string": parsed.query.encode(),
            "root_path": "",
            "headers": raw_headers,
            "client": (self.client_ip, 12345),
            "server": (self.host, 80),
        }
        sent = False
        status = 500
        response_headers: list[tuple[str, str]] = []
        chunks_out: list[bytes] = []

        async def receive():
            nonlocal sent
            if sent:
                return {"type": "http.disconnect"}
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        async def send(message: dict[str, Any]) -> None:
            nonlocal status, response_headers
            if message["type"] == "http.response.start":
                status = message["status"]
                response_headers = [
                    (key.decode("latin-1"), value.decode("latin-1"))
                    for key, value in message.get("headers", [])
                ]
            elif message["type"] == "http.response.body":
                chunks_out.append(message.get("body", b""))

        asyncio.run(self.application(scope, receive, send))
        for raw in [value for key, value in response_headers if key.lower() == "set-cookie"]:
            cookie = SimpleCookie()
            cookie.load(raw)
            for key, morsel in cookie.items():
                if morsel.value:
                    self.cookies[key] = urllib.parse.unquote(morsel.value)
                else:
                    self.cookies.pop(key, None)
        return ClientResponse(status, response_headers, b"".join(chunks_out))

    def get(self, path: str, **kwargs) -> ClientResponse:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> ClientResponse:
        return self.request("POST", path, **kwargs)
