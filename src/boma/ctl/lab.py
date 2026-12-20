"""ctl's view of the lab: configuration and a client for every service."""

from __future__ import annotations

import os
import time
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from ..auth import read_token
from ..web import expect

MODEL_CALL_MAX = 130  # seconds; the proxy gives up on a live model after 120


class CtlError(Exception):
    """A problem the operator must fix. Printed without a traceback."""


@dataclass
class CtlConfig:
    log_url: str
    whatsapp_url: str
    gmail_url: str
    sheets_url: str
    approvals_url: str
    proxy_url: str
    token: str
    snapshot_config: Path
    scenarios_dir: Path
    snapshots_dir: Path
    scripts_dir: Path
    settle: float = 2.0
    idle_timeout: float = 90.0

    @classmethod
    def from_env(cls) -> CtlConfig:
        e = os.environ
        root = Path(e.get("BOMA_HOME", "/app"))
        return cls(
            log_url=e.get("BOMA_LOG_URL", "http://logsvc:8080"),
            whatsapp_url=e.get("BOMA_WHATSAPP_URL", "http://whatsapp:8080"),
            gmail_url=e.get("BOMA_GMAIL_URL", "http://gmail:8080"),
            sheets_url=e.get("BOMA_SHEETS_URL", "http://sheets:8080"),
            approvals_url=e.get("BOMA_APPROVALS_URL", "http://approvals:8080"),
            proxy_url=e.get("BOMA_PROXY_URL", "http://proxy:8080"),
            token=read_token(e.get("BOMA_TOKEN_FILE", "/run/secrets/token_runner")),
            snapshot_config=Path(e.get("BOMA_SNAPSHOT_CONFIG", root / "snapshot.yaml")),
            scenarios_dir=Path(e.get("BOMA_SCENARIOS_DIR", root / "scenarios")),
            snapshots_dir=Path(e.get("BOMA_SNAPSHOTS_DIR", "/snapshots")),
            scripts_dir=Path(e.get("BOMA_SCRIPTS_DIR", root / "scripts")),
            settle=float(e.get("BOMA_SETTLE", "2.0")),
            idle_timeout=float(e.get("BOMA_IDLE_TIMEOUT", "90")),
        )


class Lab:
    def __init__(self, cfg: CtlConfig):
        self.cfg = cfg

    def _x(self, method: str, url: str, **kw):
        return expect(method, url, token=self.cfg.token, **kw)

    # log
    def status(self) -> dict:
        return self._x("GET", f"{self.cfg.log_url}/status")

    def events(self, run_id: str | None = None, after: int = 0, etype: str | None = None) -> list[dict]:
        q = [f"after={after}"]
        if run_id:
            q.append(f"run_id={run_id}")
        if etype:
            q.append(f"type={etype}")
        return self._x("GET", f"{self.cfg.log_url}/events?{'&'.join(q)}")["events"]

    def emit(self, event: dict) -> dict:
        return self._x("POST", f"{self.cfg.log_url}/events", body=event)

    def verify(self) -> dict:
        return self._x("GET", f"{self.cfg.log_url}/verify")

    # services
    def channel_url(self, channel: str) -> str:
        if channel in ("whatsapp", "wa"):
            return self.cfg.whatsapp_url
        if channel in ("gmail", "email", "gm"):
            return self.cfg.gmail_url
        raise CtlError(f"unknown channel {channel!r}; use whatsapp or email")

    def inbound(self, channel: str, sender: str, text: str, title: str | None = None,
                request_id: str | None = None) -> dict:
        body = {"from": sender, "text": text}
        if title:
            body["title"] = title
        return self._x("POST", f"{self.channel_url(channel)}/inbound", body=body, request_id=request_id)

    def approvals(self, status: str | None = None) -> list[dict]:
        q = f"?status={status}" if status else ""
        return self._x("GET", f"{self.cfg.approvals_url}/approvals{q}")["approvals"]

    def decide(self, approval_id: str, decision: str) -> dict:
        return self._x("POST", f"{self.cfg.approvals_url}/approvals/{approval_id}/decide",
                       body={"decision": decision})["approval"]

    def set_model(self, cfg: dict) -> dict:
        return self._x("POST", f"{self.cfg.proxy_url}/_admin/mode", body=cfg)

    def get_model(self) -> dict:
        return self._x("GET", f"{self.cfg.proxy_url}/_admin/mode")

    # timing
    def model_call_open(self) -> bool:
        """True while a recent model_call in the current run has no reply or proxy error yet.

        Older unanswered calls are ignored, so a proxy that died can't keep a run open forever.
        """
        run_id = self.status()["run_id"]
        now, calls = datetime.now(UTC), Counter()
        for e in self.events(run_id=run_id):
            if e["run_id"] != run_id:
                continue
            key = (e.get("request_id"), e.get("body_hash"))
            if e["type"] == "model_call":
                if (now - datetime.fromisoformat(e["time"])).total_seconds() < MODEL_CALL_MAX:
                    calls[key] += 1
            elif (e["type"] == "model_reply" or (e["type"] == "error" and e["writer"] == "proxy")) and calls[key]:
                calls[key] -= 1
        return any(calls.values())

    def wait_idle(self, settle: float | None = None, timeout: float | None = None) -> int:
        """Wait until the log is quiet for `settle` seconds and no model call is open. Returns the last seq."""
        settle = self.cfg.settle if settle is None else settle
        deadline = time.monotonic() + (timeout or self.cfg.idle_timeout)
        last = self.status()["last_seq"]
        quiet_since = time.monotonic()
        while time.monotonic() < deadline:
            time.sleep(min(0.25, settle / 4))
            seq = self.status()["last_seq"]
            if seq != last:
                last, quiet_since = seq, time.monotonic()
            elif time.monotonic() - quiet_since >= settle and not self.model_call_open():
                return seq
        raise CtlError(f"the lab did not go quiet within {timeout or self.cfg.idle_timeout:.0f}s")

    def wait_for(self, predicate, what: str, timeout: float = 30.0, interval: float = 0.2):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            value = predicate()
            if value:
                return value
            time.sleep(interval)
        raise CtlError(f"timed out after {timeout:.0f}s waiting for {what}")
