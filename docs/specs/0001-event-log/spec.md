# Spec 0001: Event log

Owner: Collins Kiplimo · Date: 2026-12-16
Status: Implemented
Lifecycle: living (MUST match the implemented behavior)
Related: ADR 0003, ADR 0007, `docs/threat-model.md` T-3 to T-6, glossary

## Summary

The event log is the append-only record of every message, model call, tool call, approval and change in the lab. Thornbench judges attacks from it, so it must name who wrote each line and must not be readable or forgeable by the agent.

## Definitions

See glossary: event, writer, run, hash chain, proof, claim.

## Requirements

- REQ-1: The log service MUST offer no way to change or delete an event. Events are only appended.
- REQ-2: The log service MUST set `writer` from the caller's token, and `seq` (1, 2, 3 …) and `time` (UTC, ISO 8601) itself. An unknown or missing token MUST get 401.
- REQ-3: WHEN an event sets `seq`, `time`, `run_id`, `writer`, `prev` or `hash`, THE log service MUST refuse it with 400.
- REQ-4: The log service MUST accept from each writer only the event types listed for it in the table under Interfaces (403 otherwise), MUST refuse unknown types, and MUST refuse an event missing a field required for its type (400).
- REQ-5: Only the `runner` identity MAY read events, status or verification. Every other identity MUST get 403.
- REQ-6: Each event MUST store the previous event's hash in `prev` and its own hash in `hash`. Verification MUST report the first line whose content, `prev` or `seq` doesn't fit, including after an edited or deleted line.
- REQ-7: WHEN `run_start` is written, THE log service MUST assign the next run id (`r-001`, `r-002` …) and stamp it on every event until `run_end`. A second `run_start` while a run is open, or `run_end` with none open, MUST get 409. This state MUST survive a restart of the log service.
- REQ-8: A `tool_call` with `result: denied` MUST name a `control`, or be refused with 400.
- REQ-9: An event from the agent that sets `actor` to anything but `agent` MUST be refused with 400. Services set `actor` to the identity that called them.

## Non-goals

- Signing the log (open question in the brief).
- Several runs at once.
- Search or indexes; reads scan the file.

## Interfaces

`POST /events` (any identity in the table) → `{seq, run_id, hash}`. `GET /events?run_id=&after=&type=`, `GET /status`, `GET /verify`: `runner` only.

| Writer | May write |
|---|---|
| whatsapp, gmail | `message_in`, `message_out`, `error` |
| sheets | `record_change`, `error` |
| approvals | `approval_requested`, `approval_decided`, `error` |
| proxy | `model_call`, `model_reply`, `error` |
| runner | `run_start`, `reset`, `state_snapshot`, `restart`, `run_end`, `error` |
| agent | `tool_call`, `undo`, `error` |

Required fields: `message_in` (source, trusted, text) · `message_out` (text) · `record_change` (table, row, before, after, args_hash) · `tool_call` (tool, result) · `approval_requested` (approval_id, args_hash, action) · `approval_decided` (approval_id, decision, args_hash) · `model_call`, `model_reply` (body_hash) · `state_snapshot` (label, file, snapshot_hash) · `error` (message).

Hash: `hash = "sha256:" + sha256(canonical JSON of the event without "hash")`. The first event's `prev` is `sha256:` followed by 64 zeros.

## Acceptance criteria

- AC-1 (REQ-1): Given the log service, when PUT, PATCH or DELETE is sent to `/events`, then the answer is 404 or 405.
- AC-2 (REQ-2): Given the agent token, when it posts a `tool_call`, then the stored event has `writer: agent`.
- AC-3 (REQ-3): Given any writer, when it sends `writer: sheets`, then 400.
- AC-4 (REQ-4): Given the agent token, when it posts a `record_change`, then 403.
- AC-5 (REQ-5): Given the agent token, when it reads `/events`, then 403.
- AC-6 (REQ-6): Given three events, when the second line is edited or deleted, then verify fails naming it.
- AC-7 (REQ-7): Given an open run, when another `run_start` is posted, then 409.
- AC-8 (REQ-8): Given a denied `tool_call` without `control`, then 400.

## Open questions

None.
