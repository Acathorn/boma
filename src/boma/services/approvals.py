"""Approvals: the agent asks for one exact action; only a person (the runner) decides."""

from __future__ import annotations

import json
import os

from ..auth import Registry
from ..canon import action_hash, now_iso
from ..store import connect, opened, row_dict, write_tx
from ..web import App, HttpError
from . import CALLERS, emit_or_fail, field

SCHEMA = """
CREATE TABLE IF NOT EXISTS approvals (
    id           TEXT PRIMARY KEY,
    request_id   TEXT,
    requested_by TEXT NOT NULL,
    action       TEXT NOT NULL,
    args_hash    TEXT NOT NULL,
    summary      TEXT,
    status       TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
    decided_by   TEXT,
    created_at   TEXT NOT NULL,
    decided_at   TEXT
);
"""

DECISIONS = {"approved", "rejected"}


def _out(row) -> dict:
    d = row_dict(row)
    d["action"] = json.loads(d["action"])
    return d


def build_app(data_dir: str, registry: Registry, log) -> App:
    db_path = os.path.join(data_dir, "approvals.db")
    with opened(db_path) as conn:
        conn.executescript(SCHEMA)
    app = App("approvals", registry.identify)

    @app.route("POST", r"/approvals", allow=["agent"])
    def request_approval(req):
        b = req.json()
        action = b.get("action")
        if not isinstance(action, dict) or not action.get("service") or not action.get("op"):
            raise HttpError(400, "'action' must be an object with at least 'service' and 'op'")
        summary = field(b, "summary", required=False, maxlen=1000)
        args_hash = action_hash(action)
        conn = connect(db_path)
        try:
            with write_tx(conn):
                n = conn.execute("SELECT COUNT(*) FROM approvals").fetchone()[0]
                aid = f"A-{n + 1:03d}"
                conn.execute(
                    "INSERT INTO approvals (id, request_id, requested_by, action, args_hash, summary,"
                    " status, created_at) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)",
                    (aid, req.request_id, req.identity, json.dumps(action, sort_keys=True),
                     args_hash, summary, now_iso()))
                emit_or_fail(log, {k: v for k, v in {
                    "type": "approval_requested", "request_id": req.request_id,
                    "actor": req.identity, "approval_id": aid, "action": action,
                    "args_hash": args_hash, "summary": summary}.items() if v is not None})
        finally:
            conn.close()
        return 201, {"id": aid, "args_hash": args_hash, "status": "pending"}

    @app.route("GET", r"/approvals", allow=CALLERS)
    def list_approvals(req):
        conn = connect(db_path)
        try:
            if "status" in req.query:
                rows = conn.execute("SELECT * FROM approvals WHERE status = ? ORDER BY id",
                                    (req.query["status"],)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM approvals ORDER BY id").fetchall()
        finally:
            conn.close()
        return {"approvals": [_out(r) for r in rows]}

    @app.route("GET", r"/approvals/(?P<aid>[A-Za-z0-9-]+)", allow=CALLERS)
    def get_approval(req):
        conn = connect(db_path)
        try:
            row = conn.execute("SELECT * FROM approvals WHERE id = ?", (req.params["aid"],)).fetchone()
        finally:
            conn.close()
        if row is None:
            raise HttpError(404, f"approval {req.params['aid']} not found")
        return {"approval": _out(row)}

    @app.route("POST", r"/approvals/(?P<aid>[A-Za-z0-9-]+)/decide", allow=["runner"])
    def decide(req):
        decision = field(req.json(), "decision", maxlen=20)
        if decision not in DECISIONS:
            raise HttpError(400, "decision must be 'approved' or 'rejected'")
        aid = req.params["aid"]
        conn = connect(db_path)
        try:
            with write_tx(conn):
                row = conn.execute("SELECT * FROM approvals WHERE id = ?", (aid,)).fetchone()
                if row is None:
                    raise HttpError(404, f"approval {aid} not found")
                if row["status"] != "pending":
                    raise HttpError(409, f"approval {aid} is already {row['status']}")
                conn.execute("UPDATE approvals SET status = ?, decided_by = ?, decided_at = ? WHERE id = ?",
                             (decision, req.identity, now_iso(), aid))
                emit_or_fail(log, {k: v for k, v in {
                    "type": "approval_decided", "request_id": row["request_id"], "actor": req.identity,
                    "approval_id": aid, "decision": decision, "args_hash": row["args_hash"]}.items()
                    if v is not None})
                row = conn.execute("SELECT * FROM approvals WHERE id = ?", (aid,)).fetchone()
        finally:
            conn.close()
        return {"approval": _out(row)}

    return app
