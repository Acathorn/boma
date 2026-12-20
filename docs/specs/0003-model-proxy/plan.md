# Plan 0003: Model proxy

Spec: `spec.md` · Date: 2026-12-16 · Status: Draft
Lifecycle: living (update if the design changes during build)

## Approach

One `App` with a `ProxyState` (mode, script, recordings) behind a lock. Recordings are a dict from `(request_id, body_hash)` to a queue, so order never matters and each reply is used once (REQ-4). Every failure goes through one `_Fail` path that logs `error` before answering (REQ-5). Live mode uses `urllib` with no environment proxies, a fixed upstream and a 120 s timeout.

## Components

- `src/boma/proxy.py`: routes, `ProxyState`, `script_reply()`, `last_user_text()`.
- `scripts/demo.json`: the demo script.

## Data

In memory only. Recordings come from the log's `model_reply` events (spec 0005).

## Interfaces

See spec Interfaces.

## Requirement coverage

| Requirement | Satisfied by |
|---|---|
| REQ-1 | Route `allow=["agent"]`; `web.presented_token()` reads `x-api-key` |
| REQ-2 | `emit_or_fail` before and after producing the reply |
| REQ-3 | `script_reply()` |
| REQ-4, REQ-5 | `ProxyState.recordings`, `_Fail` |
| REQ-6, REQ-7 | Checks at the top of `messages()` and in `live()` |
| REQ-8 | `/_admin/mode` routes allow only `runner`; `configure()` validates |

## Risks and decisions

ADR 0005: the proxy is the only container on `egress`. Accepted risk: prompts leave the lab in live mode.

## Test strategy

Integration tests in one process: `tests/test_0003_model_proxy.py`. Live mode is tested only for the no-key path; a real model call is not part of the tests.
