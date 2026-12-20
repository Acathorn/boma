# Tasks 0006: Lab isolation

Spec: `spec.md` · Plan: `plan.md` · Date: 2026-12-16
Lifecycle: living (status is updated as work proceeds)

## TASK-1: Write tests for REQ-1 … REQ-8 (REQ-7 needs Docker)

- Status: done
- Role: test-writer
- Spec refs: REQ-1 … REQ-8 (REQ-7 needs Docker)
- Depends on: none
- Read: `spec.md`
- May edit: `tests/test_0006_isolation.py`, `tests/harness.py`
- MUST NOT edit: `src/`
- Done when: every REQ has a `test_reqN_*` test (or a `[verified by: …]` note)
- Notes: written on 2026-12-16 alongside the code (ADR 0007)

## TASK-2: Implement

- Status: done
- Role: implementer
- Spec refs: REQ-1 … REQ-8 (REQ-7 needs Docker)
- Depends on: TASK-1
- Read: `spec.md`, `plan.md`
- May edit: docker-compose.yml, Dockerfile, bin/boma, src/boma/probe.py
- MUST NOT edit: `tests/`
- Done when: `tests/test_0006_isolation.py` passes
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

## TASK-4: Run the probe in the Docker lab

- Status: blocked
- Role: implementer
- Spec refs: REQ-7
- Depends on: rootless Docker installed on the Ubuntu laptop (`docs/runbooks/first-time-setup.md`)
- Read: `docs/runbooks/run-the-lab.md`
- May edit: nothing unless a check fails
- MUST NOT edit: `tests/`
- Done when: `bin/boma probe` prints every check as PASS
- Notes:
