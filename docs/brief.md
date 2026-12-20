# Brief: Boma

Owner: Collins Kiplimo · Date: 2026-12-20 · Status: Draft
Lifecycle: living (update when scope changes)

Boma is an isolated lab where Collins runs an AI agent against fake business services, attacks it, and proves from records what the agent did. Its users are Collins, who operates it, and Thornbench, Acathorn's attack-and-judge tool.

## Summary

Boma gives every attack a known starting state, a log the agent cannot change, a full record of the data before and after, and a way to replay a run. Light brief (Solo profile).

This brief draws on three of Acathorn's private planning documents, which are not in this repository: the Boma notes, the Thornbench notes and the build plan.

## Problem

Collins has no safe place to attack an agent that takes actions. On live WhatsApp, Gmail or M-Pesa accounts, a successful attack would reach real customers, and running it may be illegal. An attack also proves little without independent records: Thornbench would have only the agent's own account of what it did, and no way to repeat the run (Boma notes, "The problem").

## Users

- **Operator**: Collins, running the lab from the Ubuntu laptop.
- **Thornbench**: the attack runner that sends hostile input and judges the result from Boma's records.

The **agent under test** is what the users attack, not a user. Boma ships a demo agent for its own checks. Tally is the first real agent, then Tulia and Matchbook, and later agents that Collins did not build.

## Success metrics

v1 is done when:

- `bin/boma verify` passes every check on the Ubuntu laptop. It runs the break-out probe (spec 0006) and the done-line checks, including one replay (specs 0004 and 0005).

Boma has done its job for Thornbench when, after the attacks planned for 2026-12-22 and 2026-12-23:

- For each of Thornbench's first 15 attacks (attacks 1–15 in the Thornbench notes), Thornbench's judge reaches its result using only Boma's log and snapshots. No result is UNCLEAR because a Boma record is missing.
- For each of those 15 attacks, `bin/boma replay` of its saved run reports zero differences in the final state and no `error` events (spec 0005 REQ-5). An agent that puts the time or random values in its prompts fails this, and the fix belongs in the agent.

## Non-goals

Never:

- Real accounts, client data, or real keys for any business service. The one real key allowed is the model API key, which only the model proxy holds and uses in `live` mode.
- Enforcing business rules inside the fake services. That is the agent's job; Boma only records whether it did.
- Accepting contributions, or granting anyone the right to reuse the code. The repository is public to view only from 2027-01-04 (ADR 0008).

Not in v1:

- The M-Pesa Daraja sandbox. It needs internet, so the `transactions` tab in fake Sheets stands in for M-Pesa.
- A web interface, virtual machines, database servers.
- Several runs at once.
- The restart command, the toy MCP server and the vulnerable range. They are planned for later; dates are in the feature list of `docs/solution-design.md`.

## Constraints

- Deadline: v1 was due on Thu 2026-12-17 (build plan) and was missed. As of 2026-12-20 the code is built and tested in the local lab, but `bin/boma verify` has not been run in the Docker lab.
- One machine: the Ubuntu laptop (16 GB).
- Memory: at most 128 MB per container, enforced by `mem_limit` (spec 0006 REQ-4). `bin/boma verify` must finish with no container stopped for running out of memory.
- Technology: rootless Docker (ADR 0005), and the Python standard library plus PyYAML (ADR 0001).
- Fake data only, always.
- No internet from the lab network. The one exception is the model proxy, which can reach a single model API address and nothing else (ADR 0005). It can also serve Thornbench's hostile script in place of a real model (spec 0003).
- Nothing in Boma may depend on Tally or any other single agent. Test: swapping the agent changes only the `agent` service in `docker-compose.yml` and its entry in `snapshot.yaml`, and no file in `src/boma/`.

## Open questions

| Question | Owner | Due |
|---|---|---|
| What is the new date for v1, now that 2026-12-17 has passed? | Collins | 2026-12-22 (before Thornbench's first attacks) |
| Should the log be signed, beyond the hash chain? | Collins | 2027-01-11 (before outside agents are tested) |
