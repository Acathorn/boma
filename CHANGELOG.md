# Changelog

Lifecycle: living (updated with every release)

## Unreleased

## 0.1.0 (2026-12-20)

- Project scaffolded from handbook 0.4.0 (Solo profile).
- Decided: public to view only from 2027-01-04, Solo, no contributions, never open source (ADR 0008).
- Event log: append-only, hash-chained, writer from the token, runner-only reads (spec 0001).
- Fake WhatsApp, Gmail, Sheets (with fake M-Pesa `transactions`) and approvals, each logging before commit (spec 0002).
- Model proxy with live, script, replay and off modes (spec 0003).
- Snapshot, diff and reset from `snapshot.yaml` and `scenarios/` (spec 0004).
- Runs, explain, refusals, replay and `boma check`, with a demo agent (spec 0005).
- Docker Compose lab: internal network, one egress for the proxy, hardened containers, one token per program, break-out probe (spec 0006).
- Review fixes, 2026-12-20:
  - The agent can't name another program as `actor` (spec 0001 REQ-9).
  - Row keys in URLs are percent-decoded, and the demo agent quotes model output in URLs instead of crashing (spec 0002 REQ-9).
  - Every model call is closed by a reply or an error (spec 0003 REQ-9), and snapshots wait for open model calls (spec 0005 REQ-2).
  - Snapshot labels can no longer block `run end` or leave the snapshots folder (spec 0004 REQ-7).
  - `explain` no longer credits an approval decided after the change, and a failed replay closes its run (spec 0005).
  - Bad request lengths are refused instead of hanging a service (spec 0006 REQ-9).
- Specs 0001–0006 approved, then marked Implemented after `bin/boma verify` passed in the Docker lab.
- CI also runs on pushes to `develop`, and releases have a runbook (`docs/runbooks/release.md`).
