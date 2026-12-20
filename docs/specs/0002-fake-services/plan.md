# Plan 0002: Fake services

Spec: `spec.md` · Date: 2026-12-16 · Status: Draft
Lifecycle: living (update if the design changes during build)

## Approach

Each service is an `App` (from `web.py`) over its own SQLite file (ADR 0002). Every write runs as `BEGIN IMMEDIATE → change → emit event → COMMIT`; if the emit fails, `emit_or_fail` raises 502 and the transaction rolls back (REQ-5). WhatsApp and Gmail share one module with a channel name. Sheets builds its tables from `config/sheets.yaml`, so new tabs need no code. Both sheets and approvals call `canon.action_hash()` (ADR 0006).

## Components

- `src/boma/services/__init__.py`: `field()`, `emit_or_fail()`.
- `src/boma/services/messaging.py`: whatsapp and gmail.
- `src/boma/services/sheets.py`: sheets and `load_schema()`.
- `src/boma/services/approvals.py`: approvals.
- `src/boma/canon.py`: canonical JSON and `action_hash()`.

## Data

- `messages(id, request_id, direction, peer, title, text, sent_by, created_at)`
- One table per tab, all columns TEXT, first column the primary key.
- `approvals(id, request_id, requested_by, action, args_hash, summary, status, decided_by, created_at, decided_at)`

## Interfaces

See spec Interfaces.

## Requirement coverage

| Requirement | Satisfied by |
|---|---|
| REQ-1, REQ-2 | `messaging.store()` |
| REQ-3, REQ-8 | `sheets.change()`, `update()` early return when nothing changed |
| REQ-4 | `canon.action_hash()` in sheets and approvals |
| REQ-5 | `store.write_tx()` + `emit_or_fail()` |
| REQ-6 | Route `allow` lists; status check in `decide()` |
| REQ-7 | `spec_for()`, `cells()`, route auth |

## Risks and decisions

Values are stored as text (numbers become strings), like a spreadsheet. ADR 0006 covers approval matching.

## Test strategy

Integration tests against the services running in one process (`tests/harness.py`), reading the log back: `tests/test_0002_fake_services.py`. REQ-5 uses services wired to a log address where nothing listens.
