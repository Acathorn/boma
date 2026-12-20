# 0003: Each program is identified by its own token

Status: Accepted
Date: 2026-12-16 · Deciders: Collins Kiplimo
Lifecycle: append-only (never rewrite after Accepted; supersede instead)

## Context and problem statement

The log must record which program wrote each event, and each service must know who called it, or a tricked agent could write events as a service. This decides how a service knows who is calling it.

## Decision drivers

- A compromised agent can't pretend to be another program
- A leaked service file can't be used to impersonate anyone
- Works under rootless Docker
- Simple enough to build in a day

## Considered options

- One random bearer token per program; services hold only SHA-256 hashes of tokens (`registry.json`)
- Mutual TLS with a certificate per container
- Identity from the caller's IP address on the Docker network

## Decision outcome

Chosen option: "One token per program, hashes in the registry", because it lets the log set `writer` and services set `actor` reliably, the agent receives only its own token, and it needs no certificate authority. Source IPs are unreliable under rootless networking.

## Consequences

- Good: forged events are refused (403 or 401); the registry can't be used to log in; the Anthropic SDK can send the token as `x-api-key`.
- Bad: tokens are bearer secrets inside the lab network, which has no TLS. That is acceptable because the network is internal and every program on it except the agent is trusted.

## Confirmation

Spec 0001 REQ-2, spec 0006 REQ-3, REQ-6, REQ-8 tests, and `bin/boma probe`.
