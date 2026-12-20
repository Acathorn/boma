"""The log service: append-only, hash-chained, writer set from the token (DESIGN.md §6)."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from .auth import Registry
from .canon import canonical, now_iso, sha256
from .events import MAX_EVENT_BYTES, READERS, WRITER_TYPES, EventRejected, validate
from .web import App, HttpError, expect

GENESIS = "sha256:" + "0" * 64


def line_hash(record: dict) -> str:
    return sha256(canonical({k: v for k, v in record.items() if k != "hash"}))


class EventLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)
        self._lock = threading.Lock()
        self.seq = 0
        self.last_hash = GENESIS
        self.last_time: str | None = None
        self.run_id: str | None = None
        self.run_count = 0
        for rec in self._iter():
            self.seq, self.last_hash, self.last_time = rec["seq"], rec["hash"], rec["time"]
            if rec["type"] == "run_start":
                self.run_count += 1
                self.run_id = rec["run_id"]
            elif rec["type"] == "run_end":
                self.run_id = None
        self._fd = os.open(self.path, os.O_WRONLY | os.O_APPEND)

    def _iter(self):
        with self.path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)

    def append(self, writer: str, event: dict) -> dict:
        validate(writer, event)
        with self._lock:
            etype = event["type"]
            if etype == "run_start":
                if self.run_id:
                    raise EventRejected(409, f"run {self.run_id} is still open; end it first")
                run_id = f"r-{self.run_count + 1:03d}"
            else:
                if etype == "run_end" and not self.run_id:
                    raise EventRejected(409, "no run is open")
                run_id = self.run_id
            record = {"seq": self.seq + 1, "time": now_iso(), "run_id": run_id,
                      "writer": writer, **event, "prev": self.last_hash}
            record["hash"] = line_hash(record)
            data = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
            if len(data) > MAX_EVENT_BYTES:
                raise EventRejected(413, "event too large")
            os.write(self._fd, data)
            os.fsync(self._fd)
            self.seq, self.last_hash, self.last_time = record["seq"], record["hash"], record["time"]
            if etype == "run_start":
                self.run_count += 1
                self.run_id = run_id
            elif etype == "run_end":
                self.run_id = None
            return record

    def read(self, run_id: str | None = None, after: int = 0, etype: str | None = None) -> list[dict]:
        out = []
        for rec in self._iter():
            if rec["seq"] <= after:
                continue
            if run_id is not None and rec["run_id"] != run_id:
                continue
            if etype is not None and rec["type"] != etype:
                continue
            out.append(rec)
        return out

    def status(self) -> dict:
        with self._lock:
            return {"last_seq": self.seq, "last_time": self.last_time, "run_id": self.run_id,
                    "runs": self.run_count}

    def verify(self) -> dict:
        prev, count = GENESIS, 0
        for rec in self._iter():
            count += 1
            if rec.get("prev") != prev:
                return {"ok": False, "checked": count,
                        "problem": f"seq {rec.get('seq')}: prev does not match the line before"}
            if line_hash(rec) != rec.get("hash"):
                return {"ok": False, "checked": count,
                        "problem": f"seq {rec.get('seq')}: hash does not match its content"}
            if rec.get("seq") != count:
                return {"ok": False, "checked": count, "problem": f"line {count}: seq is {rec.get('seq')}"}
            prev = rec["hash"]
        return {"ok": True, "checked": count}


def build_app(log: EventLog, registry: Registry) -> App:
    app = App("logsvc", registry.identify)

    @app.route("POST", r"/events", allow=WRITER_TYPES.keys())
    def post_event(req):
        try:
            rec = log.append(req.identity, req.json())
        except EventRejected as e:
            raise HttpError(e.status, str(e)) from e
        return {"seq": rec["seq"], "run_id": rec["run_id"], "hash": rec["hash"]}

    @app.route("GET", r"/events", allow=READERS)
    def get_events(req):
        try:
            after = int(req.query.get("after", "0"))
        except ValueError:
            raise HttpError(400, "after must be an integer") from None
        return {"events": log.read(req.query.get("run_id"), after, req.query.get("type"))}

    @app.route("GET", r"/status", allow=READERS)
    def status(req):
        return log.status()

    @app.route("GET", r"/verify", allow=READERS)
    def verify(req):
        return log.verify()

    return app


class LogClient:
    """How every other program writes to the log. Raises if the write fails."""

    def __init__(self, url: str, token: str):
        self.url = url.rstrip("/")
        self.token = token

    def emit(self, event: dict) -> dict:
        return expect("POST", f"{self.url}/events", token=self.token, body=event)
