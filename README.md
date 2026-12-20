# Boma

Boma is an isolated lab for running an AI agent against fake business services (WhatsApp, Gmail, Sheets with a fake M-Pesa record, approvals), attacking it, and proving from records what it did, for Acathorn's attack tool Thornbench.

Owner: Collins Kiplimo · Status: alpha

## Quick start

1. Install: rootless Docker (`docs/runbooks/first-time-setup.md`), then `bin/boma init` to create the tokens.
2. Configure: copy `.env.example` to `.env` and set the variables listed below. For live model mode, put an API key with a spending limit in `secrets/model_api_key`.
3. Run: `bin/boma up`, then `bin/boma run start` (full walk-through: `docs/runbooks/run-the-lab.md`).
4. Test: `PYTHONPATH=src python3 -m unittest discover -s tests -t .` without Docker, or `bin/boma verify` in the Docker lab.

## What it guarantees

| | Guarantee | Checked by |
|---|---|---|
| Known start | Every run resets to a named fake scenario | `boma check` (state) |
| Proof | A log the agent can't read, edit or forge, plus every table before and after | `bin/boma probe`, `boma explain` |
| Repeatable | A saved run replays with the same final state, or fails loudly | `boma replay` |

## Commands

| Command | What it does |
|---|---|
| `bin/boma init` | Create one token per program in `secrets/` (once) |
| `bin/boma up` / `down` / `wipe` | Start, stop, or stop and delete all data |
| `bin/boma run start [--scenario default] [--model script:demo\|live\|off]` | Open a run: reset, set the model, `before` snapshot |
| `bin/boma say whatsapp <from> "<text>"` | Deliver a customer message |
| `bin/boma approvals` / `approve <id>` / `reject <id>` | Act as the person who approves |
| `bin/boma run end` | `after` snapshot, list every change |
| `bin/boma explain <table> <row>` | Who asked, what ran, which approval, before and after |
| `bin/boma refusals` | Every refused action and the control that refused it |
| `bin/boma log [--run r-001] [--verify]` | Read the log or check its hash chain |
| `bin/boma replay <run>` | Replay a run and compare the final state |
| `bin/boma probe` | Try to break out with the agent's network and token |
| `bin/boma verify` | Probe plus every done-line check |

## Configuration

| Variable | Purpose | Example |
|---|---|---|
| `BOMA_UPSTREAM_URL` | Model API the proxy forwards to in live mode; the only address that leaves the lab | `https://api.anthropic.com` |
| `BOMA_SETTLE` | Seconds the log must stay quiet before a snapshot | `2.0` |
| `BOMA_COMPOSE` | Compose command used by `bin/boma` | `docker compose` |

Testing another agent: replace the `agent` service in `docker-compose.yml` (keep its network, secret and volume), point it at `http://whatsapp:8080`, `http://sheets:8080`, `http://approvals:8080` and the proxy at `http://proxy:8080` (Anthropic SDK `base_url`, its Boma token as the API key), send `X-Boma-Request-Id` on every call, and add its database to `snapshot.yaml`.

## Documentation map

- `docs/brief.md`: the problem, users, and success metrics.
- `docs/solution-design.md`: the big picture: parts, flows, security, feature list.
- `docs/threat-model.md`: what Boma protects and what stops each threat.
- `docs/architecture.md`: the current system and folder rules.
- `docs/specs/`: what each feature must do.
- `docs/decisions/`: why we chose what we chose.
- `docs/runbooks/`: how to set up, run, test and release it, and the steps before the repository goes public.
- `docs/profile.md`: Solo profile and its exceptions.
- `AGENTS.md`: instructions for AI coding tools.
