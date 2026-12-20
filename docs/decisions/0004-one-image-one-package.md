# 0004: One image and one package for every container

Status: Accepted
Date: 2026-12-16 · Deciders: Collins Kiplimo
Lifecycle: append-only (never rewrite after Accepted; supersede instead)

## Context and problem statement

Boma has eight kinds of containers. Each could be its own package and image, or all could share one.

## Decision drivers

- Shared code (HTTP, tokens, hashing) must be identical everywhere, or hashes won't match
- Fast builds on one laptop
- The local lab must run the same code

## Considered options

- One package `boma` and one image; the command chooses the role (`python -m boma serve sheets`)
- One package and image per service

## Decision outcome

Chosen option: "One package and one image", because canonical hashing must be the same code in approvals, sheets and ctl, and one build serves every container and the local lab.

## Consequences

- Good: one build; no version skew; the local lab imports the same modules.
- Bad: every container carries every module (a few hundred KB). Folder rules in `docs/architecture.md` keep the parts separate.

## Confirmation

`docker-compose.yml` uses `image: boma:dev` for every service.
