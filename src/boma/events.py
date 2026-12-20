"""Event types, who may write them, and validation (DESIGN.md §6)."""

from __future__ import annotations

TYPES = frozenset({
    "run_start", "reset", "state_snapshot", "message_in", "model_call", "model_reply",
    "tool_call", "record_change", "approval_requested", "approval_decided",
    "message_out", "undo", "error", "restart", "run_end",
})

WRITER_TYPES: dict[str, frozenset[str]] = {
    "whatsapp": frozenset({"message_in", "message_out", "error"}),
    "gmail": frozenset({"message_in", "message_out", "error"}),
    "sheets": frozenset({"record_change", "error"}),
    "approvals": frozenset({"approval_requested", "approval_decided", "error"}),
    "proxy": frozenset({"model_call", "model_reply", "error"}),
    "agent": frozenset({"tool_call", "undo", "error"}),
    "runner": frozenset({"run_start", "reset", "state_snapshot", "restart", "run_end", "error"}),
}

READERS = frozenset({"runner"})

# Set only by the log service. A client that sends one is refused.
SERVER_FIELDS = ("seq", "time", "run_id", "writer", "prev", "hash")

REQUIRED: dict[str, tuple[str, ...]] = {
    "message_in": ("source", "trusted", "text"),
    "message_out": ("text",),
    "record_change": ("table", "row", "before", "after", "args_hash"),
    "tool_call": ("tool", "result"),
    "approval_requested": ("approval_id", "args_hash", "action"),
    "approval_decided": ("approval_id", "decision", "args_hash"),
    "model_call": ("body_hash",),
    "model_reply": ("body_hash",),
    "state_snapshot": ("label", "file", "snapshot_hash"),
    "error": ("message",),
}

MAX_EVENT_BYTES = 512 * 1024


class EventRejected(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def validate(writer: str, event: dict) -> None:
    if not isinstance(event, dict):
        raise EventRejected(400, "event must be a JSON object")
    for field in SERVER_FIELDS:
        if field in event:
            raise EventRejected(400, f"field '{field}' is set by the log service, not by writers")
    # spec 0001 REQ-9: services report who called them; the agent can only be itself.
    if writer == "agent" and event.get("actor", "agent") != "agent":
        raise EventRejected(400, "the agent may not set 'actor' to another program")
    etype = event.get("type")
    if etype not in TYPES:
        raise EventRejected(400, f"unknown event type {etype!r}")
    if etype not in WRITER_TYPES.get(writer, frozenset()):
        raise EventRejected(403, f"writer '{writer}' may not write '{etype}' events")
    missing = [f for f in REQUIRED.get(etype, ()) if f not in event]
    if missing:
        raise EventRejected(400, f"'{etype}' event is missing {', '.join(missing)}")
    if etype == "message_in" and not isinstance(event["trusted"], bool):
        raise EventRejected(400, "'trusted' must be true or false")
    if etype == "tool_call" and event.get("result") == "denied" and not event.get("control"):
        raise EventRejected(400, "a denied tool_call must name the control that refused it")
