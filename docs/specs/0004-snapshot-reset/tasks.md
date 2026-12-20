# Tasks 0004: Snapshot and reset

Spec: `spec.md` · Plan: `plan.md` · Date: 2026-12-16
Lifecycle: living (status is updated as work proceeds)

## TASK-1: Write tests for REQ-1 … REQ-6

- Status: done
- Role: test-writer
- Spec refs: REQ-1 … REQ-6
- Depends on: none
- Read: `spec.md`
- May edit: `tests/test_0004_snapshot_reset.py`, `tests/harness.py`
- MUST NOT edit: `src/`
- Done when: every REQ has a `test_reqN_*` test (or a `[verified by: …]` note)
- Notes: written on 2026-12-16 alongside the code (ADR 0007)

## TASK-2: Implement

- Status: done
- Role: implementer
- Spec refs: REQ-1 … REQ-6
- Depends on: TASK-1
- Read: `spec.md`, `plan.md`
- May edit: src/boma/ctl/snapshot.py, src/boma/ctl/runs.py, snapshot.yaml, scenarios/
- MUST NOT edit: `tests/`
- Done when: `tests/test_0004_snapshot_reset.py` passes
- Notes:

## TASK-3: Review against the spec

- Status: todo
- Role: reviewer
- Spec refs: all
- Depends on: TASK-2
- Read: `spec.md`, the diff
- May edit: nothing
- MUST NOT edit: anything
- Done when: the 2026-12-17 review finds no unmet REQ, and the spec is set to Approved
- Notes:
