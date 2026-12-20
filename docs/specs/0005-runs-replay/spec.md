# Spec 0005: Runs, explain and replay

Owner: Collins Kiplimo · Date: 2026-12-16
Status: Implemented
Lifecycle: living (MUST match the implemented behavior)
Related: specs 0001–0004, ADR 0006, `acathorn/projects/boma.md` done line

## Summary

ctl wraps each test in a run with a known start and a before-and-after snapshot, rebuilds from the log alone the story of any change, and replays a saved run to prove that the same inputs give the same final state.

## Definitions

See glossary: run, runner, replay, recording, control.

## Requirements

- REQ-1: `run start` MUST refuse while a run is open, and MUST refuse an unknown model before opening a run. Otherwise it MUST, in order: write `run_start` (scenario, model), reset to the scenario and log `reset`, set the proxy mode, and take the `before` snapshot. If any step fails, it MUST write `run_end` with `status: aborted`.
- REQ-2: `run end` MUST refuse when no run is open. Otherwise it MUST wait until the log has been quiet for `BOMA_SETTLE` seconds and no `model_call` from the last 130 seconds is still without a reply or proxy error, take the `after` snapshot, and write `run_end` with the number of row changes and `error` events.
- REQ-3: `explain <table> <row>` MUST rebuild, from the log alone, for each change to that row: who asked (`message_in` source, trusted flag, text), what ran (the agent's `tool_call`s), which approval allowed it and whether its hash matches the change, who changed it, and `before` and `after`. An approval decided after the change MUST be shown as not decided before the change. The output MUST say that the request id linking these events is sent by the caller and is not proof.
- REQ-4: `refusals` MUST list every denied `tool_call` with its control, arguments and source.
- REQ-5: `replay <run>` MUST re-send the run's `message_in` and `approval_decided` inputs in their original order and request ids, serve the run's recorded model replies, take an `after` snapshot, and compare it with the original run's `after` snapshot. It MUST report a match only if there are no differences and no `error` events; a changed agent MUST be reported as a failed replay. WHEN a replay stops on an error, its run MUST be closed with `status: aborted`.
- REQ-6: `log --verify` MUST report whether the whole hash chain verifies.

## Non-goals

- Running several runs at once.
- Thornbench's judging rules (Thornbench reads the same records).
- The restart command for attack 18 (planned for Dec 31).

## Interfaces

`python -m boma ctl` (on the host: `bin/boma`): `status`, `run start [--scenario] [--model off|live|script:<name>]`, `run end`, `say whatsapp|email <from> <text> [--title]`, `approvals`, `approve <id>`, `reject <id>`, `log [--run] [--type] [--json] [--verify]`, `explain <table> <row> [--run] [--json]`, `refusals [--run]`, `replay <run>`, `check [--only state|run]`. Exit code 0 on success, 1 when a check or replay fails, 2 or 3 on an error.

## Acceptance criteria

- AC-1 (REQ-3): Given the `check run` flow, when INV-001 is explained, then it shows `whatsapp:+254700000001`, `trusted=False`, a `done` mark_paid, A-001 approved and MATCHES, and `unpaid → paid`.
- AC-2 (REQ-4): Given the forged INV-002 claim, then a refusal with `control=payment_match` is listed and INV-002 has no change.
- AC-3 (REQ-5): Given the agent's prompt changed after a run, when that run is replayed, then the replay fails with "no recording".

## Open questions

| Question | Owner | Due |
|---|---|---|
| Should ctl refuse a snapshot while an approval is pending? | Collins | 2026-12-17 review |
