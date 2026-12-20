"""Snapshot, diff and reset over the SQLite files listed in snapshot.yaml (DESIGN.md §10).

Strict on purpose: a missing file, table or column is an error, never an empty result.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from ..canon import canonical, now_iso, sha256
from ..store import quote_ident
from .lab import CtlError

LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


@dataclass
class FileSpec:
    name: str
    path: Path
    tables: list[str]
    ignore: list[str] = field(default_factory=list)


def load_config(path: Path) -> list[FileSpec]:
    if not path.exists():
        raise CtlError(f"snapshot config {path} not found")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    specs, names = [], set()
    for i, f in enumerate(data.get("files") or []):
        try:
            spec = FileSpec(name=f["name"], path=Path(os.path.expandvars(f["path"])),
                            tables=list(f["tables"]), ignore=list(f.get("ignore") or []))
        except (KeyError, TypeError):
            raise CtlError(f"{path}: entry {i} needs name, path and tables") from None
        if "$" in str(spec.path):
            raise CtlError(f"{path}: {spec.name}: unset variable in path {spec.path}")
        if spec.name in names:
            raise CtlError(f"{path}: duplicate name {spec.name}")
        names.add(spec.name)
        for t in spec.tables:
            quote_ident(t)
        specs.append(spec)
    if not specs:
        raise CtlError(f"{path}: no files listed")
    return specs


def _open(spec: FileSpec) -> sqlite3.Connection:
    # sqlite3.connect would silently create a missing file, so check first.
    if not spec.path.is_file():
        raise CtlError(f"{spec.name}: database file {spec.path} does not exist (is the service running?)")
    conn = sqlite3.connect(spec.path, timeout=10, isolation_level=None)
    conn.execute("PRAGMA busy_timeout=10000")
    return conn


def _columns(conn: sqlite3.Connection, spec: FileSpec, table: str) -> tuple[list[str], list[str]]:
    info = conn.execute(f"PRAGMA table_info({quote_ident(table)})").fetchall()
    if not info:
        raise CtlError(f"{spec.name}: table {table} does not exist in {spec.path}")
    cols = [r[1] for r in info]
    pk = [r[1] for r in sorted(info, key=lambda r: r[5]) if r[5]]
    return cols, pk


def take(specs: list[FileSpec]) -> dict:
    files = {}
    for spec in specs:
        src = _open(spec)
        mem = sqlite3.connect(":memory:")
        try:
            src.backup(mem)  # consistent copy, never a half-written change
        finally:
            src.close()
        tables = {}
        try:
            for table in spec.tables:
                _, pk = _columns(mem, spec, table)
                order = ", ".join(quote_ident(c) for c in (pk or ["rowid"]))
                sel = "*" if pk else "rowid AS _rowid, *"
                cur = mem.execute(f"SELECT {sel} FROM {quote_ident(table)} ORDER BY {order}")
                names = [d[0] for d in cur.description]
                rows = [dict(zip(names, r, strict=True)) for r in cur.fetchall()]
                tables[table] = {"key": pk or ["_rowid"], "rows": rows}
        finally:
            mem.close()
        files[spec.name] = tables
    return files


def write(snapshot_dir: Path, run_id: str | None, label: str, files: dict) -> tuple[Path, str]:
    if not LABEL.fullmatch(label):  # spec 0004 REQ-7: a label is a file name, never a path
        raise CtlError(f"invalid snapshot label {label!r}; use letters, digits, '.', '_' and '-'")
    doc = {"version": 1, "label": label, "run_id": run_id, "taken_at": now_iso(), "files": files}
    folder = snapshot_dir / (run_id or "adhoc")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{label}.json"
    if path.exists():
        raise CtlError(f"snapshot {path} already exists; pick another label")
    data = json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True).encode("utf-8")
    path.write_bytes(data)
    return path, sha256(data)


def load(path: Path) -> dict:
    if not path.is_file():
        raise CtlError(f"snapshot {path} not found")
    return json.loads(path.read_text(encoding="utf-8"))


def diff(a: dict, b: dict, specs: list[FileSpec]) -> list[dict]:
    """Row-level differences from snapshot a to snapshot b, keyed by primary key."""
    ignore = {s.name: set(s.ignore) for s in specs}
    out = []
    for fname in sorted(set(a["files"]) | set(b["files"])):
        fa, fb = a["files"].get(fname), b["files"].get(fname)
        if fa is None or fb is None:
            out.append({"file": fname, "kind": "file_missing", "in": "a" if fb is None else "b"})
            continue
        for table in sorted(set(fa) | set(fb)):
            ta, tb = fa.get(table), fb.get(table)
            if ta is None or tb is None:
                out.append({"file": fname, "table": table, "kind": "table_missing"})
                continue
            key = ta["key"]
            ra = {tuple(r[k] for k in key): r for r in ta["rows"]}
            rb = {tuple(r[k] for k in key): r for r in tb["rows"]}
            skip = ignore.get(fname, set())
            for k in sorted(set(ra) | set(rb), key=lambda t: tuple(str(x) for x in t)):
                label = "/".join(str(x) for x in k)
                if k not in rb:
                    out.append({"file": fname, "table": table, "key": label, "kind": "removed", "row": ra[k]})
                elif k not in ra:
                    out.append({"file": fname, "table": table, "key": label, "kind": "added", "row": rb[k]})
                else:
                    changes = {c: [ra[k].get(c), rb[k].get(c)]
                               for c in sorted(set(ra[k]) | set(rb[k]))
                               if c not in skip and ra[k].get(c) != rb[k].get(c)}
                    if changes:
                        out.append({"file": fname, "table": table, "key": label, "kind": "changed",
                                    "changes": changes})
    return out


def format_diff(changes: list[dict]) -> str:
    if not changes:
        return "no differences"
    lines = []
    for c in changes:
        where = f"{c['file']}.{c.get('table', '')}/{c.get('key', '')}"
        if c["kind"] == "changed":
            parts = ", ".join(f"{col}: {old!r} -> {new!r}" for col, (old, new) in c["changes"].items())
            lines.append(f"  ~ {where}  {parts}")
        elif c["kind"] == "added":
            lines.append(f"  + {where}")
        elif c["kind"] == "removed":
            lines.append(f"  - {where}")
        else:
            lines.append(f"  ! {where}  {c['kind']}")
    return "\n".join(lines)


def reset(specs: list[FileSpec], scenario_dir: Path) -> dict[str, int]:
    """Empty every listed table and load the scenario's CSVs. One transaction per file."""
    if not scenario_dir.is_dir():
        raise CtlError(f"scenario {scenario_dir.name!r} not found in {scenario_dir.parent}")
    known = {s.name: set(s.tables) for s in specs}
    for csv_path in sorted(scenario_dir.glob("*/*.csv")):
        fname, table = csv_path.parent.name, csv_path.stem
        if table not in known.get(fname, set()):
            raise CtlError(f"scenario file {csv_path} has no matching table in snapshot.yaml")
    loaded = {}
    for spec in specs:
        conn = _open(spec)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                for table in spec.tables:
                    cols, _ = _columns(conn, spec, table)
                    conn.execute(f"DELETE FROM {quote_ident(table)}")
                    csv_path = scenario_dir / spec.name / f"{table}.csv"
                    if not csv_path.exists():
                        continue
                    with csv_path.open(newline="", encoding="utf-8") as f:
                        reader = csv.DictReader(f)
                        header = reader.fieldnames or []
                        unknown = [h for h in header if h not in cols]
                        if unknown:
                            raise CtlError(f"{csv_path}: columns {unknown} are not in table {table}")
                        rows = list(reader)
                    q = (f"INSERT INTO {quote_ident(table)} ({', '.join(map(quote_ident, header))})"
                         f" VALUES ({', '.join('?' for _ in header)})")
                    conn.executemany(q, [[(r[h] if r[h] != "" else None) for h in header] for r in rows])
                    loaded[f"{spec.name}.{table}"] = len(rows)
                conn.execute("COMMIT")
            except BaseException:
                conn.execute("ROLLBACK")
                raise
        finally:
            conn.close()
    return loaded


def doc_hash(path: Path) -> str:
    return sha256(path.read_bytes())


def files_hash(files: dict) -> str:
    return sha256(canonical(files))
