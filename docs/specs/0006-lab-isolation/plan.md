# Plan 0006: Lab isolation

Spec: `spec.md` · Date: 2026-12-16 · Status: Draft
Lifecycle: living (update if the design changes during build)

## Approach

Isolation is declared in `docker-compose.yml` with a YAML anchor (`x-hardened`) applied to every service, so no container can miss a setting. Secrets are Compose file secrets created by `bin/boma init`. The probe is a one-shot service in the `tools` profile with exactly the agent's network and token; its forge checks are the same code the unit tests run.

## Components

- `docker-compose.yml`, `Dockerfile`: networks, hardening, secrets, volumes.
- `bin/boma`: `init` and the Compose wrapper.
- `src/boma/probe.py`: egress and forge checks.

## Data

`secrets/token_<identity>`, `secrets/registry.json`, `secrets/model_api_key`.

## Interfaces

See spec Interfaces.

## Requirement coverage

| Requirement | Satisfied by |
|---|---|
| REQ-1 – REQ-5 | `docker-compose.yml`, `Dockerfile` |
| REQ-6 | `bin/boma init` |
| REQ-7 | `probe.egress_checks()` in the probe container |
| REQ-8 | `probe.forge_checks()` |

## Risks and decisions

ADR 0005. The egress test can't run without Docker, so REQ-7 is marked `[verified by: bin/boma probe]`.

## Test strategy

`tests/test_0006_isolation.py` reads the Compose file and Dockerfile, runs `bin/boma init` in a temporary folder, and runs the forge checks against the in-process lab. REQ-7 is checked by `bin/boma probe` after `bin/boma up`.
