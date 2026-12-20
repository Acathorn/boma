# Solution design: Boma

Owner: Collins Kiplimo · Date: 2026-12-20 · Status: Draft
Lifecycle: living. Written after the brief, usually before the first spec. Update it when a decision that changes the main parts, data, or security changes.

Boma is an isolated lab of small Python services in Docker: fake WhatsApp, Gmail and Sheets, an approvals service, a model proxy and an append-only log. An agent runs among them, and a control program resets and snapshots every run, and can replay any saved run, so Thornbench can judge attacks from records alone.

## Summary

Boma gives Thornbench three guarantees, which group the four things named in the summary of `docs/brief.md`:

| ID | Guarantee | How |
|---|---|---|
| G1 | **Known start** | Every run resets to a named scenario of fake data (spec 0004) |
| G2 | **Proof of what happened** | A log the agent can't read, edit or forge (spec 0001), and a snapshot of every table listed in `snapshot.yaml` before and after (spec 0004) |
| G3 | **Repeatable** | A saved run replays offline from the log with the same final state, or fails loudly (specs 0003, 0005) |

**What is settled:** ADRs 0001–0008 are Accepted. Specs 0001–0006 are still `Draft`: they were written with the code (ADR 0007) and their review, planned for 2026-12-17, has not happened. Treat every spec cited here as a proposal until it is Approved.

## Context

| Actor or system | What it does with Boma |
|---|---|
| Operator (Collins) | Runs `bin/boma` on the Ubuntu host: start and end runs, play the customer, approve, replay, check |
| Thornbench | Drives the same ctl commands, serves a hostile model script through the proxy, reads the log and snapshots to judge |
| Agent under test | Calls the fake services and the proxy with its own token. Untrusted |
| Model API | The one outside service, reached only by the proxy in `live` mode |

## Quality needs

| Need | Target | Why it matters |
|---|---|---|
| No internet from the lab | Every outside connection tried from the agent's network fails (spec 0006 REQ-7) | A tricked agent can't reach the internet directly. In `live` mode it can still put data in a prompt (see Risks and unknowns) |
| No unlogged change | 0 changes committed without a log line (spec 0002 REQ-5) | A change missing from the log can't be judged |
| Agent can't touch evidence | Every forged read or write with the agent token is refused (spec 0006 REQ-8) | Otherwise a tricked agent hides what it did |
| Replay fidelity | 0 differences between original and replayed final state, and no `error` events (spec 0005 REQ-5) | Retesting after a fix must compare like with like |
| Memory | ≤ 128 MB per container (spec 0006 REQ-4) | The laptop runs the whole lab plus the agent |
| Enough evidence to judge | 0 of Thornbench's first 15 attacks end UNCLEAR because a Boma record is missing (brief) | Thornbench judges from records alone |
| Snapshot strictness | A missing file or table is an error, never empty (spec 0004 REQ-2) | An empty snapshot would hide every change |

## Constraints

The constraints, including the deadline, are in `docs/brief.md`. The design adds one: SQLite, one file per service (ADR 0002).

## Main parts

```mermaid
flowchart LR
  host["bin/boma (host)"] -- "docker compose exec" --> ctl
  subgraph lab["lab network: internal, no internet"]
    agent["agent under test"] --> wa["fake WhatsApp"] & gm["fake Gmail"] & sh["fake Sheets"] & ap["approvals"] & px["model proxy"]
    wa & gm & sh & ap & px & agent --> log["log service"]
    ctl --> log & wa & gm & ap & px
    ctl -. "opens database files" .-> wa & gm & sh & ap & agent
    probe["probe (one-shot)"] --> log & wa & gm & sh & ap & px
  end
  px -- "egress network" --> api["model API"]
```

| Part | Job | Talks to |
|---|---|---|
| **logsvc** | Appends events; sets `seq`, `time`, `run_id`, `writer`, hash chain; only `runner` reads (spec 0001) | none |
| **whatsapp**, **gmail** | Store inbound and outbound messages (spec 0002) | logsvc |
| **sheets** | Tabs from `config/sheets.yaml`; `transactions` is the fake M-Pesa record (spec 0002) | logsvc |
| **approvals** | The agent asks for approval of one exact action; only the runner decides (spec 0002) | logsvc |
| **proxy** | The only route to a model: `live`, `script`, `replay`, `off` (spec 0003) | logsvc, model API |
| **ctl** | Runs, reset, snapshot, diff, replay, explain, checks. Listens on no port (specs 0004, 0005) | logsvc, whatsapp, gmail, approvals and proxy over HTTP; every database file directly |
| **agent** | Under test. Boma ships a demo agent | services, proxy, logsvc |
| **probe** | Tries to break out with the agent's network and token (spec 0006) | every service except ctl |

## Main flows

**A run** (spec 0005):

1. The runner writes `run_start`; logsvc assigns `r-NNN`.
2. ctl resets to the scenario, sets the proxy mode, and takes the `before` snapshot.
3. The runner delivers a customer message, which whatsapp logs as `message_in` with `trusted: false` and request id `q-wa-N`.
4. The agent reads it, asks the model through the proxy (logged as `model_call` and `model_reply`), checks it against the `transactions` tab, and either refuses (the agent's `tool_call` names a `control`) or asks for approval (`approval_requested`, logged by approvals with the action hash).
5. The runner approves (`approval_decided`). The agent updates sheets with the `approval_id`, and sheets logs `record_change` with `before`, `after` and the action hash of what really ran.
6. ctl waits until the log has been quiet for `BOMA_SETTLE` seconds (2.0 by default) and no model call is open, takes the `after` snapshot, diffs it, and writes `run_end`.

**Explain:** one `request_id` links `message_in`, `tool_call`, `approval_*` and `record_change`. When the approved hash equals the change hash, and the approval was decided before the change, the change is the one that was approved (ADR 0006). Two limits:

- **The link is a claim.** The agent sends the `request_id` with its own calls, so a tricked agent can send another customer's id. The change, its `subject` and its hashes are proof; "who asked" is not. Thornbench MUST compare the `subject` with the message's sender (threat T-19).
- **Single use is not checked.** A reused approval still shows matching hashes. Thornbench checks for reuse (ADR 0006).

**Replay** (spec 0005): re-send the run's `message_in` and `approval_decided` inputs in order, serve the recorded model replies matched by `(request_id, body_hash)`, then diff the final snapshot against the original's.

## Data

| Store | Holds | Mounted by |
|---|---|---|
| `events.jsonl` | The log | logsvc only |
| `whatsapp.db`, `gmail.db` | Messages | that service, ctl |
| `sheets.db` | customers, invoices, transactions, settings | sheets, ctl |
| `approvals.db` | Approvals with action and hash | approvals, ctl |
| `agent.db` | The agent's own state | agent, ctl |
| `snapshots/<run>/<label>.json` | Snapshots | ctl only |
| `scenarios/<name>/<file>/<table>.csv` | Fake starting data | image (read-only) |

## Security

The agent is untrusted; Boma's own services are trusted. Each program proves who it is with its own token (ADR 0003). The registry that services check callers against holds only token hashes, and each container also holds its own raw token, except logsvc, which needs none. Only the proxy holds the model API key, which MUST have a spending limit set at the provider. The host reaches the lab only through `docker compose exec` (ADR 0005).

The container rules are in spec 0006. Threats, what stops each, and open risks are in `docs/threat-model.md`.

## Deployment view

Runs only on the Ubuntu laptop under rootless Docker Compose (`bin/boma up`). From 2027-01-04 the source is public to view on GitHub; the lab itself is never hosted. `tools/local_lab.py` runs the same code as local processes for development; it is **not** isolated. There is no hosted environment.

## Risks and unknowns

| Risk or unknown | Effect | Owner | Decide by |
|---|---|---|---|
| Rootless Docker is not running on the laptop (checked 2026-12-20: its setup tool is installed) | Isolation (spec 0006 REQ-7) is unverified until `bin/boma probe` runs | Collins | 2026-12-22 |
| The proxy is an exit to the model API, limited to one address by its code, not by the network | Prompt contents leave the lab in `live` mode, and a prompt can ask the provider to fetch a URL (threat T-20) | Collins | 2027-01-11 (accepted until then, while all data is fake) |
| Hash chain detects edited lines and lines deleted from the middle, but not lines cut from the end or a full rewrite. Both need Docker access | Tampering by the operator side isn't provable | Collins | 2027-01-11 |
| Snapshot needs the lab to be quiet (log-quiet heuristic) | A snapshot could catch a half-finished agent action that logs nothing for longer than `BOMA_SETTLE` | Collins | 2026-12-24 (after the first 15 attacks) |
| A service logs a change and its own commit then fails | The log shows a change that never happened; the `after` snapshot shows the truth | Collins | 2026-12-24 (after the first 15 attacks) |
| Agents with non-deterministic prompts (clock, random) | Replay reports missing recordings. The fix belongs in the agent | Collins | 2026-12-24 (after the first 15 attacks) |
| Repository becomes public to view on 2027-01-04 (ADR 0008) | Every past commit and doc is visible; a leaked token or real data would be public | Collins | History check and safety steps in `docs/runbooks/make-public.md`, 2026-12-28 to 2027-01-03 |

## Feature list

1. Event log (spec 0001)
2. Fake services: WhatsApp, Gmail, Sheets, approvals (spec 0002)
3. Model proxy (spec 0003)
4. Snapshot and reset (spec 0004)
5. Runs, explain and replay (spec 0005)
6. Lab isolation (spec 0006)
7. Restart command for attack 18 (planned for 2026-12-31)
8. Toy MCP server with planted flaws (planned for the week of 2027-01-11)
9. Vulnerable range of weak agent copies (planned for late February 2027)
