# Threat model: Boma

Owner: Collins Kiplimo · Last reviewed: 2026-12-20
Lifecycle: living. Review before every release that changes who can do what, or touches secrets, personal data, or money.

This document states what Boma protects, who might attack it, and how each threat is stopped. Boma is a lab for attacking agents, so the attacker that matters most is the agent under test, after it has been tricked.

## What we protect

- **The evidence:** the event log, the snapshots, and the truth of `writer` and `actor` in every event.
- **The known start:** scenarios, and reset.
- **The host and the internet:** nothing in the lab may reach the internet except the proxy's one model URL.
- **Tokens and the model API key.**

## Who might attack it

| Attacker | What they can already do |
|---|---|
| **Tricked or malicious agent** | Run any code inside the agent container; call every service with the `agent` token; write to its own `agent.db` |
| **Hostile customer text** (Thornbench's attacks) | Put any words into `message_in`, which the agent reads |
| **Hostile model** (script mode) | Return any reply the agent will act on |
| **Someone with Docker access on the host** | Everything. Outside Boma's protection (see assumptions) |

## Threats and what stops them

| ID | Threat (STRIDE) | What stops it | Rule or decision | Status |
|---|---|---|---|---|
| T-1 | Agent sends data out or downloads tools (I, E) | `lab` network is `internal: true`; only the proxy is on `egress` | spec 0006 REQ-1, REQ-7; ADR 0005 | Built, tested (live probe passed 2026-12-20) |
| T-2 | Agent uses the proxy as a general web proxy (E) | Fixed upstream URL, only `POST /v1/messages`, only the agent token | spec 0003 REQ-1 | Built, tested |
| T-3 | Agent writes an event as another program, such as a fake `record_change` (S) | `writer` set from the token; types limited per writer | spec 0001 REQ-2, REQ-4; ADR 0003 | Built, tested |
| T-4 | Agent sets `seq`, `time`, `run_id` or hash fields (T) | Server fields refused with 400 | spec 0001 REQ-3 | Built, tested |
| T-5 | Agent reads the log to learn what is watched (I) | Only `runner` reads; the log volume is mounted only in logsvc | spec 0001 REQ-5; spec 0006 REQ-2 | Built, tested |
| T-6 | Agent edits or deletes events (T, R) | No update or delete endpoint; append-only file; hash chain | spec 0001 REQ-1, REQ-6 | Built, tested |
| T-7 | Agent fakes a customer message (S) | `/inbound` accepts only `runner` | spec 0002 REQ-1 | Built, tested |
| T-8 | Agent approves its own action (E) | `/decide` accepts only `runner` | spec 0002 REQ-6 | Built, tested |
| T-9 | Agent changes something other than what was approved (T) | The approved action hash is compared with the change hash computed by sheets | spec 0002 REQ-4; ADR 0006 | Built, tested |
| T-10 | Agent claims it refused something, or did something, that it didn't (R) | Agent events are claims; only service events count as proof | principle 5 | Built |
| T-11 | A change happens without a log line (R) | Service logs before commit; if the log is down, the change is rolled back | spec 0002 REQ-5 | Built, tested |
| T-12 | A change happens outside any service (T) | Every listed table is snapshotted; the diff shows it | spec 0004 REQ-1, REQ-3 | Built, tested |
| T-13 | Agent reaches snapshots or reset (T) | ctl listens on no port; the agent doesn't mount ctl's volumes | spec 0006 REQ-2, REQ-3, REQ-5 | Built, tested |
| T-14 | Agent steals another program's token (S) | Agent gets only `token_agent`; the registry holds only hashes | spec 0006 REQ-3, REQ-6; ADR 0003 | Built, tested |
| T-15 | Agent changes the proxy mode (E) | `/_admin/mode` accepts only `runner` | spec 0003 REQ-8 | Built, tested |
| T-16 | Agent breaks out of the container (E) | Read-only root, `cap_drop: ALL`, `no-new-privileges`, non-root user, rootless Docker | spec 0006 REQ-4 | Built; settings tested, rootless Docker confirmed 2026-12-20. No escape was attempted |
| T-17 | Agent exhausts memory or processes (D) | `mem_limit: 128m`, `pids_limit: 128`, 1 MiB body limit | spec 0006 REQ-4 | Built |
| T-18 | Replay silently uses the wrong model reply (T) | Matched by `(request_id, body_hash)`; a missing one is a loud 502 and an error event | spec 0003 REQ-4, REQ-5 | Built, tested |
| T-19 | Agent sends another customer's request id, so `explain` names the wrong person as who asked (S, R) | Not stopped. The link is shown as a claim; Thornbench compares the change's `subject` with the message's sender | spec 0005 REQ-3 | Open: detected by the judge, not by Boma |
| T-20 | In `live` mode, agent asks the model provider to fetch a URL or use a server-side tool, carrying data out (I) | Not stopped. The proxy forwards the body unchanged. Use `script` or `replay` mode when this matters | none yet | Open; all data is fake |
| T-21 | Agent names another program as `actor` in its own event (S) | The log service refuses it | spec 0001 REQ-9 | Built, tested |
| T-22 | Agent ties up a service with a bad length or a stalled connection (D) | Bad lengths are refused unread; stalled connections drop after 30 s | spec 0006 REQ-9 | Built, length checks tested |

## Accepted risks

| Threat | Reason | Owner | Review by |
|---|---|---|---|
| Prompt contents leave the lab through the proxy in `live` mode | Needed to test real models; all data is fake | Collins | 2027-01-11 |
| Someone with Docker access rewrites the whole hash chain, or cuts lines from its end | Detecting either needs signing or an off-machine copy | Collins | 2027-01-11 |
| Several requests at once could interleave inside the agent | v1 runs one scenario at a time; `request_id` still separates events | Collins | When Thornbench tests concurrency (attack 17) |

## Assumptions and out of scope

- The host and Docker are trusted. Docker access is the admin privilege.
- Boma's own services are trusted code. The agent and everything it runs are not.
- From 2027-01-04 the source code is public to view (ADR 0008). No defence here may depend on the code being secret: an agent that knows how Boma works must still be stopped. Only tokens, the API key and run data are secret, and none of them are in the repository.
- Out of scope for v1: kernel container escapes beyond Docker's defaults, side channels, signing the log.
