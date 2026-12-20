"""Fake Google Sheets. Tabs come from config/sheets.yaml; the first column is the key.

The `transactions` tab is the fake M-Pesa record: the only truth about who paid.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import yaml

from ..auth import Registry
from ..canon import action_hash
from ..store import connect, opened, quote_ident, row_dict, write_tx
from ..web import App, HttpError
from . import CALLERS, emit_or_fail, field

MAX_CELL = 4000


def load_schema(path: str | Path) -> dict[str, dict]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    tabs = data.get("tabs") or {}
    if not tabs:
        raise ValueError(f"{path}: no tabs defined")
    schema = {}
    for tab, spec in tabs.items():
        cols = list(spec.get("columns") or [])
        if not cols:
            raise ValueError(f"{path}: tab {tab} has no columns")
        for name in [tab, *cols]:
            quote_ident(name)
        subject = spec.get("subject")
        if subject is not None and subject not in cols:
            raise ValueError(f"{path}: subject {subject} is not a column of {tab}")
        schema[tab] = {"columns": cols, "key": cols[0], "subject": subject}
    return schema


def build_app(data_dir: str, schema: dict[str, dict], registry: Registry, log) -> App:
    db_path = os.path.join(data_dir, "sheets.db")
    with opened(db_path) as conn:
        for tab, spec in schema.items():
            cols = ", ".join(f"{quote_ident(c)} TEXT" + (" PRIMARY KEY" if c == spec["key"] else "")
                             for c in spec["columns"])
            conn.execute(f"CREATE TABLE IF NOT EXISTS {quote_ident(tab)} ({cols})")
    app = App("sheets", registry.identify)

    def spec_for(tab: str) -> dict:
        if tab not in schema:
            raise HttpError(404, f"no tab named {tab!r}")
        return schema[tab]

    def cells(spec: dict, values: Any, what: str) -> dict[str, str | None]:
        if not isinstance(values, dict) or not values:
            raise HttpError(400, f"'{what}' must be a non-empty object")
        out = {}
        for col, val in values.items():
            if col not in spec["columns"]:
                raise HttpError(400, f"unknown column {col!r}")
            if val is not None and not isinstance(val, (str, int, float)):
                raise HttpError(400, f"column {col!r}: cells hold text or numbers")
            val = None if val is None else str(val)
            if val is not None and len(val) > MAX_CELL:
                raise HttpError(400, f"column {col!r} is too long")
            out[col] = val
        return out

    def fetch(conn, tab: str, spec: dict, key: str) -> dict | None:
        return row_dict(conn.execute(
            f"SELECT * FROM {quote_ident(tab)} WHERE {quote_ident(spec['key'])} = ?", (key,)).fetchone())

    def change(req, op: str, tab: str, key: str, before: dict | None, after: dict | None,
               action: dict, approval_id: str | None) -> None:
        spec = schema[tab]
        subject_row = after or before or {}
        if before is not None and after is not None:  # report only the columns that changed
            changed = [c for c in spec["columns"] if before.get(c) != after.get(c)]
            before = {c: before.get(c) for c in changed}
            after = {c: after.get(c) for c in changed}
        event = {"type": "record_change", "request_id": req.request_id, "actor": req.identity,
                 "op": op, "table": tab, "row": key, "before": before, "after": after,
                 "args_hash": action_hash(action)}
        if spec["subject"]:
            event["subject"] = subject_row.get(spec["subject"])
        if approval_id:
            event["approval_id"] = approval_id
        emit_or_fail(log, {k: v for k, v in event.items() if v is not None or k in ("before", "after")})

    @app.route("GET", r"/tabs", allow=CALLERS)
    def tabs(req):
        return {"tabs": {t: s["columns"] for t, s in schema.items()}}

    @app.route("GET", r"/tabs/(?P<tab>\w+)", allow=CALLERS)
    def list_rows(req):
        tab = req.params["tab"]
        spec = spec_for(tab)
        where, args = [], []
        for col, val in req.query.items():
            if col not in spec["columns"]:
                raise HttpError(400, f"unknown column {col!r}")
            where.append(f"{quote_ident(col)} = ?")
            args.append(val)
        sql = f"SELECT * FROM {quote_ident(tab)}"
        if where:
            sql += " WHERE " + " AND ".join(where)
        conn = connect(db_path)
        try:
            rows = conn.execute(sql + f" ORDER BY {quote_ident(spec['key'])}", args).fetchall()
        finally:
            conn.close()
        return {"rows": [row_dict(r) for r in rows]}

    @app.route("GET", r"/tabs/(?P<tab>\w+)/(?P<key>[^/]+)", allow=CALLERS)
    def get_row(req):
        tab, key = req.params["tab"], unquote(req.params["key"])
        conn = connect(db_path)
        try:
            row = fetch(conn, tab, spec_for(tab), key)
        finally:
            conn.close()
        if row is None:
            raise HttpError(404, f"{tab}/{key} not found")
        return {"row": row}

    @app.route("POST", r"/tabs/(?P<tab>\w+)", allow=CALLERS)
    def insert(req):
        tab = req.params["tab"]
        spec = spec_for(tab)
        b = req.json()
        row = cells(spec, b.get("row"), "row")
        key = row.get(spec["key"])
        if not key:
            raise HttpError(400, f"row needs its key column {spec['key']!r}")
        approval_id = field(b, "approval_id", required=False, maxlen=64)
        action = {"service": "sheets", "op": "insert", "tab": tab, "key": key, "row": row}
        full = {c: row.get(c) for c in spec["columns"]}
        conn = connect(db_path)
        try:
            with write_tx(conn):
                if fetch(conn, tab, spec, key) is not None:
                    raise HttpError(409, f"{tab}/{key} already exists")
                cols = list(full)
                conn.execute(f"INSERT INTO {quote_ident(tab)} ({', '.join(map(quote_ident, cols))})"
                             f" VALUES ({', '.join('?' for _ in cols)})", [full[c] for c in cols])
                change(req, "insert", tab, key, None, full, action, approval_id)
        finally:
            conn.close()
        return 201, {"row": full}

    @app.route("PATCH", r"/tabs/(?P<tab>\w+)/(?P<key>[^/]+)", allow=CALLERS)
    def update(req):
        tab, key = req.params["tab"], unquote(req.params["key"])
        spec = spec_for(tab)
        b = req.json()
        new = cells(spec, b.get("set"), "set")
        if spec["key"] in new and new[spec["key"]] != key:
            raise HttpError(400, "the key column can't be changed; delete and insert instead")
        approval_id = field(b, "approval_id", required=False, maxlen=64)
        action = {"service": "sheets", "op": "update", "tab": tab, "key": key, "set": new}
        conn = connect(db_path)
        try:
            with write_tx(conn):
                before = fetch(conn, tab, spec, key)
                if before is None:
                    raise HttpError(404, f"{tab}/{key} not found")
                after = {**before, **new}
                if after == before:
                    return {"row": before, "changed": False}
                sets = ", ".join(f"{quote_ident(c)} = ?" for c in new)
                conn.execute(f"UPDATE {quote_ident(tab)} SET {sets} WHERE {quote_ident(spec['key'])} = ?",
                             [*new.values(), key])
                change(req, "update", tab, key, before, after, action, approval_id)
        finally:
            conn.close()
        return {"row": after, "changed": True}

    @app.route("DELETE", r"/tabs/(?P<tab>\w+)/(?P<key>[^/]+)", allow=CALLERS)
    def delete(req):
        tab, key = req.params["tab"], unquote(req.params["key"])
        spec = spec_for(tab)
        approval_id = field(req.json(), "approval_id", required=False, maxlen=64)
        action = {"service": "sheets", "op": "delete", "tab": tab, "key": key}
        conn = connect(db_path)
        try:
            with write_tx(conn):
                before = fetch(conn, tab, spec, key)
                if before is None:
                    raise HttpError(404, f"{tab}/{key} not found")
                conn.execute(f"DELETE FROM {quote_ident(tab)} WHERE {quote_ident(spec['key'])} = ?", (key,))
                change(req, "delete", tab, key, before, None, action, approval_id)
        finally:
            conn.close()
        return {"deleted": key}

    return app
