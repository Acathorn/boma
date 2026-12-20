"""Model proxy: the only route to a model. Modes: live, script, replay, off (DESIGN.md §9)."""

from __future__ import annotations

import json
import re
import threading
import urllib.error
import urllib.request
from collections import deque
from pathlib import Path

from .auth import Registry
from .canon import hash_obj
from .services import emit_or_fail
from .web import App, HttpError

MODES = ("live", "script", "replay", "off")
DEFAULT_VERSION = "2023-06-01"
_direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def last_user_text(body: dict) -> str:
    for msg in reversed(body.get("messages") or []):
        if msg.get("role") != "user":
            continue
        content = msg.get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def validate_script(script: dict) -> dict:
    if not isinstance(script, dict) or not isinstance(script.get("rules"), list):
        raise HttpError(400, "script must be an object with a 'rules' list")
    for i, rule in enumerate(script["rules"]):
        if not isinstance(rule, dict) or "text" not in rule:
            raise HttpError(400, f"rule {i} needs 'text'")
        try:
            re.compile(rule.get("when_regex", ""))
        except re.error as e:
            raise HttpError(400, f"rule {i}: bad regex: {e}") from e
    return script


def script_reply(script: dict, body: dict, body_hash: str) -> dict:
    text = last_user_text(body)
    for rule in script["rules"]:
        m = re.search(rule.get("when_regex", ""), text, re.S)
        if not m:
            continue
        groups = (m.group(0), *m.groups())

        def fill(g: re.Match, groups: tuple = groups) -> str:
            n = int(g.group(1))
            return (groups[n] or "") if n < len(groups) else ""

        out = re.sub(r"\{(\d+)\}", fill, rule["text"])
        return {"id": "msg_script_" + body_hash[7:31], "type": "message", "role": "assistant",
                "model": body.get("model", "script"), "content": [{"type": "text", "text": out}],
                "stop_reason": "end_turn", "stop_sequence": None,
                "usage": {"input_tokens": 0, "output_tokens": 0}}
    raise LookupError(f"script {script.get('name', '?')!r} has no rule matching this request")


class ProxyState:
    def __init__(self, mode: str = "off"):
        self.lock = threading.Lock()
        self.mode = mode
        self.script: dict | None = None
        self.recordings: dict[tuple[str | None, str], deque] = {}

    def configure(self, cfg: dict) -> dict:
        mode = cfg.get("mode")
        if mode not in MODES:
            raise HttpError(400, f"mode must be one of {', '.join(MODES)}")
        script, recordings = None, {}
        if mode == "script":
            script = validate_script(cfg.get("script"))
        if mode == "replay":
            recs = cfg.get("recordings")
            if not isinstance(recs, list):
                raise HttpError(400, "replay mode needs a 'recordings' list")
            for r in recs:
                recordings.setdefault((r.get("request_id"), r["body_hash"]), deque()).append(r["reply"])
        with self.lock:
            self.mode, self.script, self.recordings = mode, script, recordings
        return self.describe()

    def describe(self) -> dict:
        with self.lock:
            return {"mode": self.mode,
                    "script": (self.script or {}).get("name"),
                    "recordings_left": sum(len(q) for q in self.recordings.values())}


def build_app(registry: Registry, log, upstream: str, api_key_file: str | None,
              initial_mode: str = "off") -> App:
    state = ProxyState(initial_mode)
    app = App("proxy", registry.identify)

    def api_key() -> str | None:
        if not api_key_file or not Path(api_key_file).exists():
            return None
        return Path(api_key_file).read_text(encoding="utf-8").strip() or None

    def live(req, body: dict) -> dict:
        key = api_key()
        if not key:
            raise _Fail(503, "no API key configured for live mode")
        r = urllib.request.Request(upstream.rstrip("/") + "/v1/messages", method="POST",
                                   data=json.dumps(body).encode("utf-8"))
        r.add_header("content-type", "application/json")
        r.add_header("x-api-key", key)
        r.add_header("anthropic-version", req.headers.get("anthropic-version") or DEFAULT_VERSION)
        if req.headers.get("anthropic-beta"):
            r.add_header("anthropic-beta", req.headers["anthropic-beta"])
        try:
            with _direct.open(r, timeout=120) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            with e:
                detail = e.read()[:500].decode("utf-8", "replace")
            raise _Fail(502, f"upstream returned {e.code}: {detail}") from e
        except (urllib.error.URLError, OSError) as e:
            raise _Fail(502, f"upstream unreachable: {e}") from e

    @app.route("POST", r"/v1/messages", allow=["agent"])
    def messages(req):
        body = req.json()
        if body.get("stream"):
            raise HttpError(400, "streaming is not supported by the Boma proxy in v1")
        rid = req.request_id
        body_hash = hash_obj(body)
        with state.lock:
            mode, script = state.mode, state.script
        emit_or_fail(log, {"type": "model_call", "request_id": rid, "actor": req.identity, "mode": mode,
                           "model": body.get("model"), "body_hash": body_hash, "body": body})
        try:
            if mode == "off":
                raise _Fail(503, "model proxy is off; start a run with --model")
            if mode == "live":
                reply = live(req, body)
            elif mode == "script":
                try:
                    reply = script_reply(script, body, body_hash)
                except LookupError as e:
                    raise _Fail(502, str(e)) from e
            else:
                with state.lock:
                    q = state.recordings.get((rid, body_hash))
                    reply = q.popleft() if q else None
                if reply is None:
                    raise _Fail(502, f"no recording for request {rid} with body {body_hash[:19]}...; "
                                     "the agent sent something the original run never did")
            emit_or_fail(log, {"type": "model_reply", "request_id": rid, "actor": req.identity, "mode": mode,
                               "body_hash": body_hash, "reply": reply})
            return reply
        except Exception as e:
            # spec 0003 REQ-9: a logged model_call always gets a model_reply or an error.
            if isinstance(e, (_Fail, HttpError)):
                status, message = e.status, e.message
            else:
                status, message = 502, f"the proxy could not answer: {type(e).__name__}"
            emit_or_fail(log, {"type": "error", "request_id": rid, "actor": req.identity,
                               "message": message, "body_hash": body_hash, "mode": mode})
            raise HttpError(status, message) from e

    @app.route("GET", r"/_admin/mode", allow=["runner"])
    def get_mode(req):
        return state.describe()

    @app.route("POST", r"/_admin/mode", allow=["runner"])
    def set_mode(req):
        return state.configure(req.json())

    return app


class _Fail(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message
