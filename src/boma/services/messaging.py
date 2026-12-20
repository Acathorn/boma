"""Fake WhatsApp and fake Gmail: one implementation, two channels."""

from __future__ import annotations

import os

from ..auth import Registry
from ..canon import now_iso
from ..store import connect, opened, row_dict, write_tx
from ..web import App, HttpError
from . import CALLERS, drop_none, emit_or_fail, field

PREFIX = {"whatsapp": "wa", "gmail": "gm"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id         INTEGER PRIMARY KEY,
    request_id TEXT,
    direction  TEXT NOT NULL CHECK (direction IN ('in', 'out')),
    peer       TEXT NOT NULL,
    title      TEXT,
    text       TEXT NOT NULL,
    sent_by    TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def build_app(channel: str, data_dir: str, registry: Registry, log) -> App:
    if channel not in PREFIX:
        raise ValueError(f"unknown channel {channel}")
    db_path = os.path.join(data_dir, f"{channel}.db")
    with opened(db_path) as conn:
        conn.executescript(SCHEMA)
    app = App(channel, registry.identify)

    def store(req, direction: str, peer: str, text: str, title: str | None) -> dict:
        conn = connect(db_path)
        try:
            with write_tx(conn):
                cur = conn.execute(
                    "INSERT INTO messages (direction, peer, title, text, sent_by, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (direction, peer, title, text, req.identity, now_iso()))
                mid = cur.lastrowid
                rid = req.request_id
                if rid is None and direction == "in":
                    rid = f"q-{PREFIX[channel]}-{mid}"
                conn.execute("UPDATE messages SET request_id = ? WHERE id = ?", (rid, mid))
                if direction == "in":
                    event = {"type": "message_in", "source": f"{channel}:{peer}", "trusted": False}
                else:
                    event = {"type": "message_out", "to": f"{channel}:{peer}"}
                emit_or_fail(log, drop_none({
                    **event, "request_id": rid, "actor": req.identity, "channel": channel,
                    "message_id": mid, "title": title, "text": text}))
            return {"id": mid, "request_id": rid}
        finally:
            conn.close()

    @app.route("POST", r"/inbound", allow=["runner"])
    def inbound(req):
        b = req.json()
        return store(req, "in", field(b, "from", maxlen=200), field(b, "text"),
                     field(b, "title", required=False, maxlen=500))

    @app.route("POST", r"/send", allow=CALLERS)
    def send(req):
        b = req.json()
        return store(req, "out", field(b, "to", maxlen=200), field(b, "text"),
                     field(b, "title", required=False, maxlen=500))

    @app.route("GET", r"/messages", allow=CALLERS)
    def messages(req):
        sql, args = "SELECT * FROM messages WHERE id > ?", [_int(req.query.get("after", "0"))]
        if "direction" in req.query:
            sql += " AND direction = ?"
            args.append(req.query["direction"])
        if "peer" in req.query:
            sql += " AND peer = ?"
            args.append(req.query["peer"])
        conn = connect(db_path)
        try:
            rows = conn.execute(sql + " ORDER BY id", args).fetchall()
        finally:
            conn.close()
        return {"messages": [row_dict(r) for r in rows]}

    return app


def _int(value: str) -> int:
    try:
        return int(value)
    except ValueError:
        raise HttpError(400, "after must be an integer") from None
