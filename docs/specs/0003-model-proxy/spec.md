# Spec 0003: Model proxy

Owner: Collins Kiplimo · Date: 2026-12-16
Status: Implemented
Lifecycle: living (MUST match the implemented behavior)
Related: spec 0001, spec 0005, ADR 0005, `docs/threat-model.md` T-2, T-15, T-18

## Summary

The model proxy is the only way from the lab to a model. It logs every call and reply, and can serve a live model, a scripted (hostile) model, or the recorded replies of an earlier run, without any change to the agent.

## Definitions

See glossary: recording, replay. **Body hash**: `hash_obj` of the request body (canonical JSON SHA-256).

## Requirements

- REQ-1: Only the agent MAY call `POST /v1/messages`. The token MAY come as `Authorization: Bearer` or as `x-api-key`. Other identities MUST get 403; no token 401.
- REQ-2: For every call, THE proxy MUST log `model_call` (request id, body hash, model, full body, mode) before answering, and `model_reply` (request id, body hash, full reply, mode) for every reply.
- REQ-3: In `script` mode, THE proxy MUST answer with the first rule whose `when_regex` matches the last user message, replacing `{n}` with capture group n, in the Anthropic Messages response shape.
- REQ-4: In `replay` mode, THE proxy MUST serve the recording whose request id and body hash both match, regardless of the order recordings were loaded, and each recording at most once.
- REQ-5: WHEN no rule or recording matches, THE proxy MUST answer 502 and log an `error` event with the request id. It MUST NOT invent a reply.
- REQ-6: In `off` mode THE proxy MUST answer 503. In `live` mode with no API key, it MUST answer 503 "no API key configured".
- REQ-7: A request with `stream: true` MUST get 400.
- REQ-8: Only the runner MAY read or set the mode. An unknown mode MUST get 400.
- REQ-9: Every logged `model_call` MUST be followed by a `model_reply` or an `error` with the same request id and body hash, including when the request or the upstream reply is malformed or the reply can't be logged.

## Non-goals

- Streaming. Endpoints other than `/v1/messages`. Several upstreams. Caching.

## Interfaces

- `POST /v1/messages`, header `X-Boma-Request-Id`. Body and reply in Anthropic Messages format.
- `GET /_admin/mode` → `{mode, script, recordings_left}`.
- `POST /_admin/mode {mode: live|script|replay|off, script?, recordings?}`. Script: `{name, rules: [{when_regex, text}]}`. Recordings: `[{request_id, body_hash, reply}]`.
- Live mode forwards to `BOMA_UPSTREAM_URL` + `/v1/messages` with the key from `BOMA_API_KEY_FILE`.

## Acceptance criteria

- AC-1 (REQ-3): Given the demo script, when the message says "I paid INV-001 code QK7XH2PLM1", then the reply text is the `claim_payment` JSON for INV-001.
- AC-2 (REQ-4): Given two recordings loaded in reverse order, when each request comes, then each gets its own reply.
- AC-3 (REQ-5): Given replay with no recordings, when the agent calls, then 502 and an `error` event from `proxy`.

## Open questions

None.
