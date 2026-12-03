"""A small, dependency-free ASGI request/response layer.

The application is server-rendered and uses only Python's standard library.
This keeps the production dependency surface to uvicorn while retaining normal
ASGI deployment, explicit routing, secure cookies, and testable request objects.
"""
from __future__ import annotations

import html
import json
import logging
import mimetypes
import re
import time
import urllib.parse
from dataclasses import dataclass, field
from email.parser import BytesParser
from email.policy import default as email_policy
from pathlib import Path
from typing import Any, Awaitable, Callable

from . import config

logger = logging.getLogger("shiva.http")

SAFE_STATIC_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SAFE_HOST = re.compile(r"^[A-Za-z0-9.:\[\]-]+$")


class HTTPError(Exception):
    def __init__(self, status: int, detail: str = ""):
        super().__init__(detail or f"HTTP {status}")
        self.status = status
        self.detail = detail or "Request could not be completed"


@dataclass
class Upload:
    filename: str
    content_type: str
    data: bytes


@dataclass
class FormData:
    values: dict[str, list[str]] = field(default_factory=dict)
    uploads: dict[str, list[Upload]] = field(default_factory=dict)

    def get(self, name: str, default: str = "") -> str:
        values = self.values.get(name)
        return values[0] if values else default

    def getlist(self, name: str) -> list[str]:
        return list(self.values.get(name, []))

    def files(self, name: str) -> list[Upload]:
        return list(self.uploads.get(name, []))

    @property
    def keys(self) -> set[str]:
        return set(self.values) | set(self.uploads)


class Request:
    def __init__(self, scope: dict[str, Any], body: bytes):
        self.scope = scope
        self.method = str(scope.get("method", "GET")).upper()
        self.path = urllib.parse.unquote(str(scope.get("path", "/"))) or "/"
        self.raw_path = self.path
        self.query_string = scope.get("query_string", b"").decode("latin-1")
        self._query = urllib.parse.parse_qs(self.query_string, keep_blank_values=True)
        self.headers: dict[str, str] = {}
        for raw_key, raw_value in scope.get("headers", []):
            key = raw_key.decode("latin-1").lower()
            value = raw_value.decode("latin-1")
            self.headers[key] = f"{self.headers[key]}, {value}" if key in self.headers else value
        self.body = body
        self._form: FormData | None = None
        self.params: dict[str, str] = {}
        self.state: dict[str, Any] = {}

    def header(self, name: str, default: str = "") -> str:
        return self.headers.get(name.lower(), default)

    def query(self, name: str, default: str = "") -> str:
        values = self._query.get(name)
        return values[0] if values else default

    def querylist(self, name: str) -> list[str]:
        return list(self._query.get(name, []))

    def cookie(self, name: str, default: str = "") -> str:
        raw = self.header("cookie", "")
        for part in raw.split(";"):
            key, sep, value = part.strip().partition("=")
            if sep and key == name:
                return urllib.parse.unquote(value)
        return default

    def content_type(self) -> str:
        return self.header("content-type", "").split(";", 1)[0].strip().lower()

    @property
    def client_ip(self) -> str:
        if config.TRUST_PROXY_HEADERS:
            forwarded = self.header("x-forwarded-for", "")
            if forwarded:
                return forwarded.split(",", 1)[0].strip()[:100]
        client = self.scope.get("client")
        return str(client[0]) if client else "unknown"

    @property
    def is_https(self) -> bool:
        if config.SITE_URL.startswith("https://"):
            return True
        proto = self.header("x-forwarded-proto", "").split(",", 1)[0].strip().lower()
        return proto == "https" or self.scope.get("scheme") == "https"

    @property
    def base_url(self) -> str:
        if config.SITE_URL:
            return config.SITE_URL
        host = self.header("host", "localhost")
        if not SAFE_HOST.match(host):
            host = "localhost"
        scheme = "https" if self.is_https else "http"
        return f"{scheme}://{host}"

    @property
    def full_url(self) -> str:
        suffix = f"?{self.query_string}" if self.query_string else ""
        return f"{self.base_url}{self.path}{suffix}"

    @property
    def form(self) -> FormData:
        if self._form is None:
            self._form = parse_form(self.body, self.header("content-type", ""))
        return self._form

    async def json(self) -> Any:
        try:
            return json.loads(self.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise HTTPError(400, "Invalid JSON") from exc


def _header_params(value: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in value.split(";"):
        if "=" not in item:
            continue
        key, raw = item.split("=", 1)
        raw = raw.strip()
        if len(raw) >= 2 and raw[0] == raw[-1] == '"':
            raw = raw[1:-1]
        result[key.strip().lower()] = raw.replace("\\\"", "\"")
    return result


def parse_multipart(body: bytes, content_type: str) -> FormData:
    params = _header_params(content_type)
    boundary = params.get("boundary", "").encode("latin-1", "ignore")
    if not boundary or len(boundary) > 200:
        raise HTTPError(400, "Invalid multipart boundary")
    delimiter = b"--" + boundary
    form = FormData()
    parser = BytesParser(policy=email_policy)
    for segment in body.split(delimiter)[1:]:
        if segment in (b"", b"--", b"--\r\n", b"--\n") or segment.startswith(b"--"):
            continue
        if segment.startswith(b"\r\n"):
            segment = segment[2:]
        elif segment.startswith(b"\n"):
            segment = segment[1:]
        head, sep, data = segment.partition(b"\r\n\r\n")
        if not sep:
            head, sep, data = segment.partition(b"\n\n")
        if not sep:
            continue
        if data.endswith(b"\r\n"):
            data = data[:-2]
        elif data.endswith(b"\n"):
            data = data[:-1]
        try:
            message = parser.parsebytes(head)
        except Exception as exc:  # malformed client payload
            raise HTTPError(400, "Invalid multipart headers") from exc
        disposition = _header_params(str(message.get("content-disposition", "")))
        name = disposition.get("name", "")
        if not name or len(name) > 100:
            continue
        filename = disposition.get("filename")
        try:
            text = data.decode("utf-8", "replace")
        except Exception:
            text = ""
        if filename is not None:
            upload = Upload(
                filename=Path(filename).name[:180],
                content_type=str(message.get_content_type()),
                data=data,
            )
            form.uploads.setdefault(name, []).append(upload)
        else:
            form.values.setdefault(name, []).append(text)
    return form


def parse_form(body: bytes, content_type: str) -> FormData:
    media_type = content_type.split(";", 1)[0].strip().lower()
    if media_type == "multipart/form-data":
        return parse_multipart(body, content_type)
    form = FormData()
    if media_type == "application/x-www-form-urlencoded":
        parsed = urllib.parse.parse_qs(body.decode("utf-8", "replace"), keep_blank_values=True)
        form.values = {key: list(values) for key, values in parsed.items()}
    return form


class Response:
    def __init__(
        self,
        body: str | bytes | dict[str, Any] | list[Any] = "",
        status: int = 200,
        content_type: str = "text/html; charset=utf-8",
        headers: list[tuple[str, str]] | None = None,
    ):
        self.status = status
        self.content_type = content_type
        self.headers = list(headers or [])
        if isinstance(body, (dict, list)):
            self.body = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self.content_type = "application/json; charset=utf-8"
        elif isinstance(body, str):
            self.body = body.encode("utf-8")
        else:
            self.body = body

    def add_header(self, name: str, value: str) -> None:
        self.headers.append((name, value))

    def set_cookie(
        self,
        name: str,
        value: str,
        max_age: int | None = None,
        path: str = "/",
        httponly: bool = True,
        samesite: str = "Lax",
        secure: bool | None = None,
    ) -> None:
        if secure is None:
            secure = config.secure_cookies()
        cookie = f"{name}={urllib.parse.quote(value, safe='')}; Path={path}; SameSite={samesite}"
        if max_age is not None:
            cookie += f"; Max-Age={max_age}"
        if httponly:
            cookie += "; HttpOnly"
        if secure:
            cookie += "; Secure"
        self.add_header("Set-Cookie", cookie)

    def delete_cookie(self, name: str, path: str = "/") -> None:
        self.set_cookie(name, "", max_age=0, path=path, secure=config.secure_cookies())


def RedirectResponse(location: str, status: int = 303) -> Response:
    if not location.startswith("/") or location.startswith("//"):
        location = "/"
    response = Response("", status=status, content_type="text/plain; charset=utf-8")
    response.add_header("Location", location)
    return response


def JSONResponse(data: Any, status: int = 200) -> Response:
    return Response(data, status=status)


def PlainTextResponse(text: str, status: int = 200) -> Response:
    return Response(text, status=status, content_type="text/plain; charset=utf-8")


def FileResponse(path: Path, content_type: str | None = None, cache_seconds: int = 3600) -> Response:
    try:
        body = path.read_bytes()
    except OSError as exc:
        raise HTTPError(404, "File not found") from exc
    guessed = content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    response = Response(body, content_type=guessed)
    response.add_header("Cache-Control", f"public, max-age={cache_seconds}")
    return response


Handler = Callable[[Request], Awaitable[Response] | Response]


@dataclass
class Route:
    method: str
    path: str
    pattern: re.Pattern[str]
    handler: Handler


class ASGIApp:
    def __init__(self, name: str = "SHIVA"):
        self.name = name
        self.routes: list[Route] = []
        self.startup_callbacks: list[Callable[[], None]] = []
        self.shutdown_callbacks: list[Callable[[], None]] = []
        self.not_found_handler: Handler | None = None
        self.error_handler: Callable[[Request, Exception], Response] | None = None

    def route(self, path: str, methods: list[str] | None = None):
        methods = methods or ["GET"]
        parts = [part for part in path.strip("/").split("/") if part]
        regex_parts = []
        for part in parts:
            if part.startswith("{") and part.endswith("}") and part[1:-1].isidentifier():
                regex_parts.append(f"(?P<{part[1:-1]}>[^/]+)")
            else:
                regex_parts.append(re.escape(part))
        pattern = re.compile("^/" + "/".join(regex_parts) + "/?$" if regex_parts else "^/?$")

        def decorator(handler: Handler):
            for method in methods:
                self.routes.append(Route(method.upper(), path, pattern, handler))
            return handler

        return decorator

    def get(self, path: str):
        return self.route(path, ["GET"])

    def post(self, path: str):
        return self.route(path, ["POST"])

    def on_startup(self, callback: Callable[[], None]) -> None:
        self.startup_callbacks.append(callback)

    def on_shutdown(self, callback: Callable[[], None]) -> None:
        self.shutdown_callbacks.append(callback)

    async def __call__(self, scope: dict[str, Any], receive: Callable, send: Callable):
        if scope["type"] == "lifespan":
            await self._lifespan(receive, send)
            return
        if scope["type"] != "http":
            return
        request: Request | None = None
        try:
            body = await self._read_body(scope, receive)
            request = Request(scope, body)
            response = await self._dispatch(request)
        except HTTPError as exc:
            if exc.status == 404 and request is not None and self.not_found_handler:
                response = await _maybe_await(self.not_found_handler(request))
            elif request is not None and self.error_handler:
                response = self.error_handler(request, exc)
            else:
                response = PlainTextResponse(f"{exc.status} — {html.escape(exc.detail)}", exc.status)
        except Exception as exc:
            logger.exception("Unhandled application error")
            if request is not None and self.error_handler:
                response = self.error_handler(request, exc)
            else:
                response = PlainTextResponse("500 — Internal server error", 500)
        await self._send_response(request, response, scope, send)

    async def _lifespan(self, receive: Callable, send: Callable) -> None:
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                try:
                    for callback in self.startup_callbacks:
                        callback()
                    await send({"type": "lifespan.startup.complete"})
                except Exception as exc:
                    logger.exception("Startup failed")
                    await send({"type": "lifespan.startup.failed", "message": str(exc)})
                    return
            elif message["type"] == "lifespan.shutdown":
                for callback in self.shutdown_callbacks:
                    callback()
                await send({"type": "lifespan.shutdown.complete"})
                return

    async def _read_body(self, scope: dict[str, Any], receive: Callable) -> bytes:
        content_length = 0
        for key, value in scope.get("headers", []):
            if key.lower() == b"content-length":
                try:
                    content_length = int(value)
                except ValueError:
                    raise HTTPError(400, "Invalid content length")
                break
        if content_length > config.MAX_BODY_BYTES:
            raise HTTPError(413, "Request is too large")
        chunks: list[bytes] = []
        total = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                break
            chunk = message.get("body", b"")
            total += len(chunk)
            if total > config.MAX_BODY_BYTES:
                raise HTTPError(413, "Request is too large")
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        return b"".join(chunks)

    async def _dispatch(self, request: Request) -> Response:
        path = request.path
        if path.startswith("/static/"):
            return self._static(request, path[len("/static/"):], config.STATIC_DIR)
        if path.startswith("/media/"):
            return self._media(request, path[len("/media/"):])
        if path == "/favicon.ico":
            return RedirectResponse("/static/favicon.svg", 302)
        allowed_methods: set[str] = set()
        for route in self.routes:
            match = route.pattern.match(path)
            if not match:
                continue
            allowed_methods.add(route.method)
            if route.method != request.method and not (request.method == "HEAD" and route.method == "GET"):
                continue
            request.params = {
                key: urllib.parse.unquote(value) for key, value in match.groupdict().items()
            }
            return await _maybe_await(route.handler(request))
        if allowed_methods:
            response = PlainTextResponse("405 — Method not allowed", 405)
            response.add_header("Allow", ", ".join(sorted(allowed_methods | {"HEAD"})))
            return response
        raise HTTPError(404, "Page not found")

    def _static(self, request: Request, relative: str, root: Path) -> Response:
        if not relative or ".." in relative.split("/") or "\\" in relative or "\x00" in relative:
            raise HTTPError(404, "File not found")
        if not all(SAFE_STATIC_NAME.match(part) for part in relative.split("/")):
            raise HTTPError(404, "File not found")
        target = (root / relative).resolve()
        try:
            target.relative_to(root.resolve())
        except ValueError as exc:
            raise HTTPError(404, "File not found") from exc
        if not target.is_file():
            raise HTTPError(404, "File not found")
        return FileResponse(target)

    def _media(self, request: Request, filename: str) -> Response:
        if not re.match(r"^[a-f0-9]{32}\.(?:jpg|png|webp)$", filename):
            raise HTTPError(404, "File not found")
        target = (config.uploads_dir() / filename).resolve()
        try:
            target.relative_to(config.uploads_dir().resolve())
        except ValueError as exc:
            raise HTTPError(404, "File not found") from exc
        response = self._static(request, filename, config.uploads_dir())
        response.add_header("X-Content-Type-Options", "nosniff")
        response.add_header("Content-Disposition", "inline")
        return response

    async def _send_response(
        self,
        request: Request | None,
        response: Response,
        scope: dict[str, Any],
        send: Callable,
    ) -> None:
        headers = list(response.headers)
        has_content_type = any(name.lower() == "content-type" for name, _ in headers)
        if has_content_type:
            # Response.content_type is already represented by an explicit header.
            content_type = next(value for name, value in headers if name.lower() == "content-type")
        else:
            content_type = response.content_type
            headers.append(("Content-Type", content_type))
        if not any(name.lower() == "content-length" for name, _ in headers):
            headers.append(("Content-Length", str(len(response.body))))
        if not any(name.lower() == "cache-control" for name, _ in headers):
            headers.append(("Cache-Control", "no-store"))
        path = request.path if request else ""
        if path.startswith("/admin") or path.startswith("/manage"):
            headers.append(("X-Robots-Tag", "noindex, nofollow"))
        headers.extend(
            [
                ("X-Content-Type-Options", "nosniff"),
                ("X-Frame-Options", "DENY"),
                ("Referrer-Policy", "strict-origin-when-cross-origin"),
                ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
                ("Cross-Origin-Opener-Policy", "same-origin"),
                ("Cross-Origin-Resource-Policy", "same-origin"),
                (
                    "Content-Security-Policy",
                    "default-src 'self'; base-uri 'self'; object-src 'none'; "
                    "frame-ancestors 'none'; img-src 'self' data:; style-src 'self'; "
                    "script-src 'self'; form-action 'self'; font-src 'self'; connect-src 'self'",
                ),
            ]
        )
        if request and request.is_https:
            headers.append(("Strict-Transport-Security", "max-age=31536000; includeSubDomains"))
        raw_headers = [
            (name.encode("latin-1", "replace"), value.encode("latin-1", "replace"))
            for name, value in headers
        ]
        await send({"type": "http.response.start", "status": response.status, "headers": raw_headers})
        body = b"" if scope.get("method", "").upper() == "HEAD" else response.body
        await send({"type": "http.response.body", "body": body})


async def _maybe_await(value: Response | Awaitable[Response]) -> Response:
    if hasattr(value, "__await__"):
        return await value  # type: ignore[misc]
    return value  # type: ignore[return-value]
