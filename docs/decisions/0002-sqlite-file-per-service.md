# 0002: One SQLite file per service

Status: Accepted
Date: 2026-12-16 · Deciders: Collins Kiplimo
Lifecycle: append-only (never rewrite after Accepted; supersede instead)

## Context and problem statement

Each fake service and the agent keep state that must be snapshotted, compared and reset, without ctl knowing each program's internals.

## Decision drivers

- Consistent copies while services run
- Reset without a service's cooperation
- Works for any agent's own database
- Under 128 MB

## Considered options

- One SQLite file per service, in its own volume, also mounted into ctl
- One shared Postgres server
- Each service exposes its own snapshot and reset API

## Decision outcome

Chosen option: "One SQLite file per service", because SQLite's backup API gives a consistent copy of any file, and ctl can snapshot and reset an agent's database the same way, through one line in `snapshot.yaml`.

## Consequences

- Good: no database server; agents plug in without code changes; WAL mode lets readers and the writer work together.
- Bad: ctl writes directly into the services' files during reset, so a reset must not happen in the middle of a run. ctl does reset only at `run start`.

## Confirmation

Spec 0004 tests. Code names no database path outside `snapshot.yaml` and each service's own data folder.
