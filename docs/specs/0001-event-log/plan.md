# Plan 0001: Event log

Spec: `spec.md` · Date: 2026-12-16 · Status: Draft
Lifecycle: living (update if the design changes during build)

## Approach

An `EventLog` class owns `events.jsonl`, opened with `O_APPEND` and `fsync` after every line. A lock serialises appends, so `seq`, the hash chain and the run state stay consistent under the threaded HTTP server. On start it reads the file once to restore `seq`, the last hash and the open run (REQ-7). Validation lives in `events.py`, separate from storage, so the rules are in one table.

## Components

- `src/boma/events.py`: types, writer-to-type table, required fields, `validate()`.
- `src/boma/logsvc.py`: `EventLog`, HTTP routes, `LogClient` used by every other program.
- `src/boma/web.py`: authentication before the handler runs.

## Data

One JSON object per line. Field order: `seq, time, run_id, writer`, the writer's fields, then `prev, hash`.

## Interfaces

See spec Interfaces.

## Requirement coverage

| Requirement | Satisfied by |
|---|---|
| REQ-1 | Only `POST /events` writes; file opened append-only |
| REQ-2 | `App.dispatch` sets `identity`; `EventLog.append` writes it as `writer` |
| REQ-3, REQ-4, REQ-8 | `events.validate()` |
| REQ-5 | Routes allow `READERS = {runner}` |
| REQ-6 | `line_hash()`, `EventLog.verify()` |
| REQ-7 | `EventLog.append` run handling; state rebuilt in `__init__` |

## Risks and decisions

ADR 0003 (identity). Reading scans the whole file; fine for lab-sized logs, revisit past ~100k events.

## Test strategy

Unit tests on `EventLog` and on the app's `dispatch` (no network): `tests/test_0001_event_log.py`.
