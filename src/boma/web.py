"""A tiny JSON HTTP server and client on the standard library.

Every Boma service uses App: routes are (method, regex, allowed identities).
Authentication happens before the handler runs, so an unauthorised caller never
reaches service code, even for ids that don't exist.
"""

from __future__ import annotations

import json
import logging
import re
import traceback
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qsl, urlsplit

log = logging.getLogger("boma.web")

MAX_BODY = 1 << 20  # 1 MiB
SOCKET_TIMEOUT = 30  # seconds a client may stall before the connection is dropped
REQUEST_ID = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")
PUBLIC = None


class HttpError(Exception):
    def __init__(self, status: int, message: str, **extra: Any):
        super().__init__(message)
        self.status = status
        self.message = message
        self.extra = extra


class Request:
    def __init__(self, method: str, path: str, query: dict[str, str], headers: Any,
                 body: Any, params: dict[str, str]):
        self.method = method
        self.path = path
        self.query = query
        self.headers = headers
        self.body = body
        self.params = params
        self.identity: str | None = None

    @property
    def request_id(self) -> str | None:
        rid = self.headers.get("X-Boma-Request-Id")
        if rid is None:
            return None
        if not REQUEST_ID.match(rid):
            raise HttpError(400, "invalid X-Boma-Request-Id")
        return rid

    def json(self) -> dict:
        if self.body is None:
            return {}
        if not isinstance(self.body, dict):
            raise HttpError(400, "body must be a JSON object")
        return self.body


def presented_token(headers: Any) -> str | None:
    auth = headers.get("Authorization") or ""
    if auth.startswith("Bearer "):
        return auth[7:].strip() or None
    # Lets an agent use the Anthropic SDK unchanged against the proxy.
    return headers.get("x-api-key") or None


Handler = Callable[[Request], Any]


class App:
    def __init__(self, name: str, identify: Callable[[str | None], str | None]):
        self.name = name
        self.identify = identify
        self.routes: list[tuple[str, re.Pattern, frozenset[str] | None, Handler]] = []
        self.route("GET", r"/healthz")(lambda req: {"ok": True, "service": name})

    def route(self, method: str, pattern: str, allow: Iterable[str] | None = PUBLIC):
        allowed = None if allow is None else frozenset(allow)

        def deco(fn: Handler) -> Handler:
            self.routes.append((method, re.compile(pattern), allowed, fn))
            return fn

        return deco

    def dispatch(self, method: str, raw_path: str, headers: Any, raw_body: bytes) -> tuple[int, Any]:
        url = urlsplit(raw_path)
        path = url.path
        query = dict(parse_qsl(url.query, keep_blank_values=True))
        path_matched = False
        for r_method, pattern, allowed, fn in self.routes:
            m = pattern.fullmatch(path)
            if not m:
                continue
            path_matched = True
            if r_method != method:
                continue
            try:
                body = json.loads(raw_body) if raw_body else None
            except (ValueError, UnicodeDecodeError):
                return 400, {"error": "body is not valid JSON"}
            req = Request(method, path, query, headers, body, m.groupdict())
            if allowed is not None:
                identity = self.identify(presented_token(headers))
                if identity is None:
                    return 401, {"error": "missing or unknown token"}
                if identity not in allowed:
                    return 403, {"error": f"'{identity}' may not call {method} {path}"}
                req.identity = identity
            try:
                result = fn(req)
            except HttpError as e:
                return e.status, {"error": e.message, **e.extra}
            except Exception:  # never leak internals to the caller
                log.error("%s %s failed\n%s", method, path, traceback.format_exc())
                return 500, {"error": "internal error"}
            if isinstance(result, tuple):
                return result
            return 200, result
        if path_matched:
            return 405, {"error": f"method {method} not allowed"}
        return 404, {"error": "not found"}

    def make_server(self, host: str, port: int) -> ThreadingHTTPServer:
        app = self

        class _Handler(BaseHTTPRequestHandler):
            server_version = f"boma-{app.name}"
            sys_version = ""
            protocol_version = "HTTP/1.1"
            timeout = SOCKET_TIMEOUT

            def _handle(self) -> None:
                # spec 0006 REQ-9: a bad length must never block or crash a handler thread.
                declared = (self.headers.get("Content-Length") or "0").strip()
                if self.headers.get("Transfer-Encoding"):
                    return self._refuse(411, "send a Content-Length; chunked bodies are not supported")
                if not (declared.isascii() and declared.isdigit()):
                    return self._refuse(400, "invalid Content-Length")
                if len(declared) > 12 or int(declared) > MAX_BODY:
                    return self._refuse(413, "body too large")
                length = int(declared)
                raw = self.rfile.read(length) if length else b""
                status, obj = app.dispatch(self.command, self.path, self.headers, raw)
                self._send(status, obj)

            def _refuse(self, status: int, message: str) -> None:
                self.close_connection = True  # the body was not read, so the connection can't be reused
                self._send(status, {"error": message})

            def _send(self, status: int, obj: Any) -> None:
                data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = do_PATCH = do_DELETE = do_PUT = _handle

            def log_message(self, fmt: str, *args: Any) -> None:
                log.info("%s %s", app.name, fmt % args)

        server = ThreadingHTTPServer((host, port), _Handler)
        server.daemon_threads = True
        return server


# ---------------------------------------------------------------- client

_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class ApiError(Exception):
    def __init__(self, status: int, body: Any, method: str, url: str):
        msg = body.get("error") if isinstance(body, dict) else body
        super().__init__(f"{method} {url} -> {status}: {msg}")
        self.status = status
        self.body = body


def call(method: str, url: str, *, token: str | None = None, body: Any = None,
         request_id: str | None = None, timeout: float = 15.0,
         headers: dict[str, str] | None = None) -> tuple[int, Any]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if request_id:
        req.add_header("X-Boma-Request-Id", request_id)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with _opener.open(req, timeout=timeout) as resp:
            return resp.status, _parse(resp.read())
    except urllib.error.HTTPError as e:
        with e:
            return e.code, _parse(e.read())


def expect(method: str, url: str, **kw: Any) -> Any:
    status, obj = call(method, url, **kw)
    if not 200 <= status < 300:
        raise ApiError(status, obj, method, url)
    return obj


def _parse(raw: bytes) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return raw.decode("utf-8", "replace")
