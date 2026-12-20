# Plan 0005: Runs, explain and replay

Spec: `spec.md` · Date: 2026-12-16 · Status: Draft
Lifecycle: living (update if the design changes during build)

## Approach

`Lab` (in `ctl/lab.py`) is a typed client for every service, using the runner token. `runs.py` builds runs, replay and explain out of it plus `snapshot.py`. "Quiet" means the log's `last_seq` hasn't changed for `settle` seconds; this needs nothing from the agent. Replay reads recordings straight from the source run's `model_reply` events, so a run id is all a replay needs. Before re-sending an approval decision, replay waits for the agent to ask for that approval id again.

## Components

- `src/boma/ctl/lab.py`: `CtlConfig`, `Lab`, `wait_idle`, `wait_for`.
- `src/boma/ctl/runs.py`: `run_start`, `run_end`, `replay`, `explain`, `refusals`.
- `src/boma/ctl/checks.py`: `check_run`, `check_state`, output.
- `src/boma/ctl/cli.py`: commands.
- `src/boma/demo_agent.py`: the agent the checks drive.

## Data

Snapshots in `snapshots/<run_id>/before.json` and `after.json`.

## Interfaces

See spec Interfaces.

## Requirement coverage

| Requirement | Satisfied by |
|---|---|
| REQ-1 | `run_start()` |
| REQ-2 | `run_end()` |
| REQ-3 | `explain()`, `checks.format_explain()` |
| REQ-4 | `refusals()` |
| REQ-5 | `replay()` |
| REQ-6 | `cli` `log --verify` → logsvc `/verify` |

## Risks and decisions

The quiet-log heuristic could snapshot too early if an agent pauses longer than `settle`. Raise `BOMA_SETTLE` for slow agents (live models).

## Test strategy

End-to-end in one process with the demo agent: `tests/test_0005_runs_replay.py`. The same flow runs in Docker as `bin/boma verify`.
