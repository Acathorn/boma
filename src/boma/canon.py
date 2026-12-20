"""Canonical JSON and hashing, shared by every program so hashes always agree."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any


def canonical(obj: Any) -> bytes:
    """Sorted keys, no whitespace, UTF-8. Two equal objects always give equal bytes."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def hash_obj(obj: Any) -> str:
    return sha256(canonical(obj))


def action_hash(action: dict) -> str:
    """Hash of one exact action, e.g. {"service": "sheets", "op": "update", ...}.

    Approvals and the service that performs the action both compute this, so an
    approval can be matched to the change that really happened (DESIGN.md §8).
    """
    return hash_obj(action)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
