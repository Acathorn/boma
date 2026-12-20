# Architecture: Boma

Owner: Collins Kiplimo · Last reviewed: 2026-12-20
Lifecycle: living. This file describes the system as it is NOW, not as it was or will be. History belongs in `decisions/`.

Boma is a lab of eight Docker containers, all built from one Python image, that runs an agent against fake services and records everything it does in an append-only log.

## Context

| Actor | Interaction |
|---|---|
| Operator | `bin/boma` on the host, which runs `docker compose`, and `python -m boma ctl …` inside the ctl container |
| Agent under test | HTTP with its own token to whatsapp, gmail, sheets, approvals, proxy and logsvc |
| Model API | HTTPS from the proxy only, in `live` mode |

## Components

| Component | Responsibility | Spec |
|---|---|---|
| `src/boma/logsvc.py` | Event log service and `LogClient` | 0001 |
| `src/boma/events.py` | Event types, writer permissions, validation | 0001 |
| `src/boma/services/messaging.py` | Fake WhatsApp and Gmail | 0002 |
| `src/boma/services/sheets.py` | Fake Sheets | 0002 |
| `src/boma/services/approvals.py` | Approvals | 0002 |
| `src/boma/proxy.py` | Model proxy | 0003 |
| `src/boma/ctl/snapshot.py` | Snapshot, diff, reset | 0004 |
| `src/boma/ctl/runs.py` | Run start and end, replay, explain | 0005 |
| `src/boma/ctl/checks.py`, `ctl/cli.py` | `boma check` and the command line | 0005 |
| `src/boma/probe.py` | Break-out probe | 0006 |
| `docker-compose.yml`, `Dockerfile` | Networks, hardening, secrets, volumes | 0006 |
| `src/boma/demo_agent.py` | Example agent used by the checks | 0005 |
| `src/boma/web.py`, `auth.py`, `canon.py`, `store.py` | Shared: HTTP server and client, tokens, canonical hashing, SQLite helpers | all |

## Folder structure and rules between folders

```
bin/boma          host CLI, standard library only (doesn't import src/)
src/boma/         every program; one entry point: python -m boma
  services/       fake services; import only web, auth, canon, store
  ctl/            runner side; talks to services only over HTTP and to DB files via snapshot.yaml
config/           sheets.yaml (tabs)
scenarios/        fake starting data
scripts/          model scripts for the proxy
snapshot.yaml     what snapshot and reset cover
tests/            unittest; tests/harness.py runs the lab in one process
tools/            local_lab.py (not isolated)
```

- `services/` MUST NOT import from `ctl/`, and `ctl/` MUST NOT import from `services/`.
- Only `snapshot.yaml` names database files. Code must not hard-code a path to another program's DB.
- `demo_agent.py` uses only HTTP and its own DB, like any outside agent.

## External dependencies

- Python 3.12 image, PyYAML (ADR 0001).
- SQLite (ADR 0002).
- Docker Compose with rootless Docker (ADR 0005).
- Anthropic Messages API, only through the proxy.

## Environments

- **Docker lab** (`bin/boma up`): the real, isolated lab.
- **Local lab** (`tools/local_lab.py`): the same code as processes on 127.0.0.1. Not isolated. For development and review only.

## Current status

Specs 0001–0006 are built and tested. On 2026-12-20, `bin/boma verify` passed in the Docker lab under rootless Docker: 20 of 20 probe checks, including no route to the internet, and 8 of 8 done-line checks. The 72 unit tests also pass. No container reached its 128 MB limit during that run. **Not yet tested:** `live` model mode, and memory use under heavier load. Planned and not built: restart command, toy MCP server, vulnerable range.
