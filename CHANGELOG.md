# Changelog

Lifecycle: living (updated with every release)

## Unreleased

- Project scaffolded from handbook 0.4.0 (Solo profile).
- Decided: public to view only from 2027-01-04, Solo, no contributions, never open source (ADR 0008).
- Event log: append-only, hash-chained, writer from the token, runner-only reads (spec 0001).
- Fake WhatsApp, Gmail, Sheets (with fake M-Pesa `transactions`) and approvals, each logging before commit (spec 0002).
- Model proxy with live, script, replay and off modes (spec 0003).
- Snapshot, diff and reset from `snapshot.yaml` and `scenarios/` (spec 0004).
- Runs, explain, refusals, replay and `boma check`, with a demo agent (spec 0005).
- Docker Compose lab: internal network, one egress for the proxy, hardened containers, one token per program, break-out probe (spec 0006).
