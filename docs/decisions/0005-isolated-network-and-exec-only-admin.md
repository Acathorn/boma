# 0005: Internal network, one egress, and admin only through docker compose exec

Status: Accepted
Date: 2026-12-16 · Deciders: Collins Kiplimo
Lifecycle: append-only (never rewrite after Accepted; supersede instead)

## Context and problem statement

The agent must not reach the internet, and the operator must still drive the lab from the host. Rootless Docker doesn't let the host reach container IPs.

## Decision drivers

- No route out for the agent
- Nothing on the lab network may hold admin power
- Works under rootless Docker

## Considered options

- `lab` network `internal: true`; only the proxy also on `egress`; no published ports; the host drives ctl through `docker compose exec`
- Publish an admin port on 127.0.0.1
- Firewall rules (iptables) on a normal network

## Decision outcome

Chosen option: "Internal network plus exec-only admin", because Docker itself enforces it, it needs no host firewall changes, and Docker access becomes the only admin privilege.

## Consequences

- Good: the agent has no route out and no admin port to find; works rootless.
- Bad: the proxy is an exit to one URL (accepted risk in the threat model). Thornbench must run its commands through `bin/boma` (`docker compose exec`).

## Confirmation

Spec 0006 REQ-1, REQ-5 tests read the Compose file; `bin/boma probe` tests the live network.
