"""Fake business services. They record faithfully; they don't enforce business rules."""

from __future__ import annotations

from typing import Any

from ..web import ApiError, HttpError

CALLERS = ("agent", "runner")


def field(body: dict, name: str, *, required: bool = True, maxlen: int = 8000) -> str | None:
    value = body.get(name)
    if value is None:
        if required:
            raise HttpError(400, f"'{name}' is required")
        return None
    if not isinstance(value, str):
        raise HttpError(400, f"'{name}' must be a string")
    if len(value) > maxlen:
        raise HttpError(400, f"'{name}' is longer than {maxlen} characters")
    return value


def emit_or_fail(log, event: dict) -> dict:
    """Write the event; if the log can't take it, abort so the caller's transaction rolls back."""
    try:
        return log.emit(event)
    except (ApiError, OSError) as e:
        raise HttpError(502, "event log unavailable; nothing was changed", detail=str(e)) from e


def drop_none(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None}
