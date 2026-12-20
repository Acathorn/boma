"""SQLite helpers. One connection per request; WAL so readers never block the writer."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,62}$")


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=10, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=10000")
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


@contextmanager
def write_tx(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """BEGIN IMMEDIATE ... COMMIT, or ROLLBACK on any exception."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def quote_ident(name: str) -> str:
    if not IDENT.match(name):
        raise ValueError(f"invalid identifier {name!r}")
    return f'"{name}"'


def row_dict(row: sqlite3.Row | None) -> dict | None:
    return None if row is None else {k: row[k] for k in row.keys()}


@contextmanager
def opened(path: str) -> Iterator[sqlite3.Connection]:
    """A connection that is always closed. (`with sqlite3.connect()` commits but never closes.)"""
    conn = connect(path)
    try:
        yield conn
    finally:
        conn.close()
