# Plan 0004: Snapshot and reset

Spec: `spec.md` · Date: 2026-12-16 · Status: Draft
Lifecycle: living (update if the design changes during build)

## Approach

ctl mounts every data volume (ADR 0002) and works on the files named in `snapshot.yaml`. Snapshot backs each file up into an in-memory SQLite database and dumps the listed tables from there, so it never reads a half-written change. Tables without a primary key use `rowid`. Reset validates the whole scenario folder first (REQ-6), then works one file per `BEGIN IMMEDIATE` transaction.

## Components

- `src/boma/ctl/snapshot.py`: `load_config`, `take`, `write`, `diff`, `format_diff`, `reset`.
- `src/boma/ctl/runs.py`: `take_snapshot`, `do_reset` (log the events).
- `src/boma/ctl/checks.py`: `check_state` (REQ-5).

## Data

Snapshot JSON: `{version, label, run_id, taken_at, files: {name: {table: {key, rows}}}}`.

## Interfaces

See spec Interfaces.

## Requirement coverage

| Requirement | Satisfied by |
|---|---|
| REQ-1 | `take()`, `write()`, `runs.take_snapshot()` |
| REQ-2 | `_open()` checks existence; `_columns()` checks the table |
| REQ-3 | `diff()` |
| REQ-4, REQ-6 | `reset()` |
| REQ-5 | `checks.check_state()` |

## Risks and decisions

Writing into a service's file while it runs relies on SQLite locking (WAL + busy timeout). Reset only happens at run start.

## Test strategy

Integration tests on real SQLite files created by the services: `tests/test_0004_snapshot_reset.py`.
