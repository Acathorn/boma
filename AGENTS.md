# AGENTS.md: Boma

Boma is an isolated lab for running, attacking and replaying AI agents against fake business services, with an append-only log as proof.

## Commands

- Install: `bin/boma init` (tokens), then `bin/boma up` (needs rootless Docker). Tests need only Python 3.11+ and PyYAML.
- Run: `bin/boma up`; without Docker, `PYTHONPATH=src python3 tools/local_lab.py` (not isolated)
- Test: `PYTHONPATH=src python3 -m unittest discover -s tests -t .` and `python3 tools/check_traceability.py`
- Lint and format: `ruff check src tests tools bin/boma`

## Where things are

- Specs: `docs/specs/<NNNN-name>/spec.md`
- Decisions: `docs/decisions/`
- Glossary: `docs/glossary.md`
- Design: `docs/solution-design.md`, `docs/threat-model.md`, `docs/architecture.md` (folder rules)

## Working rules

- Read the spec referenced by your task before writing anything.
- Reference the REQ-n you are satisfying in code comments or test names. Tests are named `test_reqN_*` in `tests/test_NNNN_*.py`.
- Update the spec and docs in the same change as the code when behavior changes.

## Guardrails

Always:
- Keep `writer` and `actor` coming from the caller's token, never from the request body.
- Log before commit in every service; a failed log write rolls the change back.
- Use fake data only (`scenarios/`); phone numbers `+2547000000NN`, emails `@example.test`.
- Run the tests and the traceability check before saying a task is done.

Ask first:
- Adding a runtime dependency (ADR 0001 allows only PyYAML).
- Adding a network, a published port, a volume mount or a secret to `docker-compose.yml`.
- Changing an event type, a required field, or who may write it (spec 0001).
- Changing the canonical action shape or hashing (ADR 0006).

Never:
- Give the agent's token or container access to the log, snapshots, reset, `/inbound`, `/decide` or `/_admin`.
- Put a real phone number, email, account, token or API key anywhere in the repo.
- Commit `secrets/` or `.env`.
- Edit the tests that judge your implementation.

## Links

- Company standards: the `standards/` folder of the Acathorn handbook repository (private)
