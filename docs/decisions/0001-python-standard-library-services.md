# 0001: Python standard library for every service

Status: Accepted
Date: 2026-12-16 · Deciders: Collins Kiplimo
Lifecycle: append-only (never rewrite after Accepted; supersede instead)

## Context and problem statement

Boma needs seven small HTTP services and a control program, each under 128 MB, built in two days and easy to audit, because the lab's own code is part of what is trusted.

## Decision drivers

- Small memory use and fast start
- Few dependencies to audit or keep updated
- One language for services, ctl, the demo agent and tests
- Easy to read

## Considered options

- Python standard library (`http.server`, `sqlite3`, `urllib`) plus PyYAML
- Python with FastAPI and Uvicorn
- Go

## Decision outcome

Chosen option: "Python standard library plus PyYAML", because it meets the memory limit, adds one dependency in total, and the same code runs in Docker and in the local lab.

## Consequences

- Good: one small image; no framework to learn or patch; tests need no extra packages.
- Bad: a hand-written ~200-line HTTP layer (`src/boma/web.py`) that Boma must maintain; no automatic API docs; `ThreadingHTTPServer` is not built for high load (Boma doesn't need it).

## Confirmation

`requirements.txt` holds only PyYAML. A new runtime dependency needs a new ADR (AGENTS.md "Ask first").
