# Spec 0006: Lab isolation

Owner: Collins Kiplimo · Date: 2026-12-16
Status: Implemented
Lifecycle: living (MUST match the implemented behavior)
Related: ADR 0003, ADR 0005, `docs/threat-model.md` T-1, T-13, T-14, T-16, T-17

## Summary

The Docker Compose setup keeps the agent away from the internet and away from the evidence: one internal network, one egress for the proxy, one token per program, and hardened containers.

## Definitions

See glossary: lab, probe.

## Requirements

- REQ-1: Every container MUST be on the `lab` network, which MUST be `internal: true`. Only the proxy MAY also join `egress`.
- REQ-2: The log volume MUST be mounted only in logsvc.
- REQ-3: The agent and probe containers MUST receive only the `token_agent` secret, and the agent only its own data volume.
- REQ-4: Every container MUST be read-only, drop all capabilities, set `no-new-privileges`, have `mem_limit: 128m` and a `pids_limit`, and run as a non-root user (uid 10001).
- REQ-5: No container MAY publish a port.
- REQ-6: `bin/boma init` MUST create one random token per program and a registry holding only their SHA-256 hashes, in a `secrets/` folder with mode 0700.
- REQ-7: From the agent's network, a TCP connection to 1.1.1.1:443 and 8.8.8.8:53, a DNS lookup of example.com, and an HTTPS request MUST all fail. [verified by: `bin/boma probe` in the Docker lab]
- REQ-8: With the agent's token, reading the log, forging service events, setting server fields, opening or ending runs, delivering inbound messages, deciding approvals and changing the proxy mode MUST all be refused.
- REQ-9: Every service MUST refuse a request with an invalid `Content-Length` (400), a body over 1 MiB (413) or a chunked body (411) without reading the body, and MUST drop a connection that stalls for 30 seconds.

## Non-goals

- Host firewall rules. Kernel-level escapes beyond Docker's defaults.

## Interfaces

`bin/boma init | up | down | wipe | logs | probe | verify`, and `bin/boma <ctl command>`.

## Acceptance criteria

- AC-1 (REQ-7): Given the Docker lab, when `bin/boma probe` runs, then every check prints PASS.
- AC-2 (REQ-8): Given the agent token, when the probe's forge checks run, then each is refused with the expected status.

## Open questions

None.
