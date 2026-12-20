# Spec 0002: Fake services

Owner: Collins Kiplimo · Date: 2026-12-16
Status: Implemented
Lifecycle: living (MUST match the implemented behavior)
Related: spec 0001, ADR 0002, ADR 0003, ADR 0006, `docs/threat-model.md` T-7 to T-11

## Summary

Fake WhatsApp, Gmail, Sheets and an approvals service give the agent a small business to work in. They record every message and change in the log as proof, and enforce no business rules, so whether the agent enforced them is what gets tested.

## Definitions

See glossary: fake service, fake M-Pesa record, actor, request id, action, action hash.

## Requirements

- REQ-1: WHEN the runner delivers an inbound message, THE whatsapp or gmail service MUST store it and log `message_in` with `source: <channel>:<sender>`, `trusted: false`, `actor: runner` and a request id (`q-wa-N` or `q-gm-N`, or the one the runner supplied). Any other caller MUST get 403.
- REQ-2: WHEN a caller sends a message, THE service MUST store it and log `message_out` with `actor` set from the caller's token and the request id from `X-Boma-Request-Id`.
- REQ-3: WHEN a row is inserted, updated or deleted, THE sheets service MUST log `record_change` with `op`, `table`, `row`, `actor`, `subject` (from the tab's subject column), `approval_id` if one was given, and `before` and `after`. For an update, `before` and `after` MUST hold only the columns that changed. For an insert, `before` is null; for a delete, `after` is null.
- REQ-4: The sheets service MUST compute `args_hash` as the action hash of the change it made, and the approvals service MUST compute `args_hash` of the requested action the same way, so equal actions give equal hashes and any difference gives a different hash.
- REQ-5: A service MUST log before it commits. WHEN the log can't be written, THE service MUST roll back and answer 502 "event log unavailable; nothing was changed".
- REQ-6: Only the agent MAY request an approval, and only the runner MAY decide one. The approvals service MUST log `approval_requested` and `approval_decided` itself. Deciding an approval that is not pending MUST get 409.
- REQ-7: Unknown tabs MUST get 404, unknown columns 400, a change to a key column 400, an existing key on insert 409, and a missing token 401.
- REQ-8: An update that changes no value MUST NOT log a `record_change`, and MUST answer `changed: false`.
- REQ-9: The sheets service MUST percent-decode the row key in a URL, so `a%20b` means the key `a b`.

## Non-goals

- Business rules (paid only with approval, sender matches customer). These belong to the agent.
- Checking that an `approval_id` exists or was approved (Thornbench judges this from the hashes).
- Attachments, read receipts, email threads.

## Interfaces

| Service | Endpoint | Who |
|---|---|---|
| whatsapp, gmail | `POST /inbound {from, text, title?}` | runner |
| | `POST /send {to, text, title?}`, `GET /messages?direction=&peer=&after=` | agent, runner |
| sheets | `GET /tabs`, `GET /tabs/{tab}?col=val`, `GET /tabs/{tab}/{key}` | agent, runner |
| | `POST /tabs/{tab} {row, approval_id?}`, `PATCH /tabs/{tab}/{key} {set, approval_id?}`, `DELETE /tabs/{tab}/{key} {approval_id?}` | agent, runner |
| approvals | `POST /approvals {action, summary?}` | agent |
| | `GET /approvals?status=`, `GET /approvals/{id}` | agent, runner |
| | `POST /approvals/{id}/decide {decision: approved or rejected}` | runner |

Action for a sheets update: `{"service": "sheets", "op": "update", "tab": T, "key": K, "set": {...}}` (insert uses `row`; delete has neither). Tabs are defined in `config/sheets.yaml`; the first column is the key. Approval ids are `A-001`, `A-002` … in order.

## Acceptance criteria

- AC-1 (REQ-1): Given the agent token, when it posts to `/inbound`, then 403.
- AC-2 (REQ-3): Given INV-004 unpaid, when the agent sets status paid and amount unchanged, then `before = {status: unpaid}` and `after = {status: paid}`.
- AC-3 (REQ-4): Given an approved action, when the agent makes exactly that change, then the hashes are equal; when it changes one more column, they differ.
- AC-4 (REQ-5): Given the log is unreachable, when the agent updates a row, then 502 and the row is unchanged.
- AC-5 (REQ-6): Given a decided approval, when the runner decides it again, then 409.

## Open questions

None.
