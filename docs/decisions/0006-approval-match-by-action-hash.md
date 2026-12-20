# 0006: Approvals are matched to changes by an action hash

Status: Accepted
Date: 2026-12-16 · Deciders: Collins Kiplimo
Lifecycle: append-only (never rewrite after Accepted; supersede instead)

## Context and problem statement

Thornbench's `approval_match` rule must decide, from proof alone, whether a change is exactly what a person approved, not just that some approval id was attached.

## Decision drivers

- Decided from service records, not agent claims
- Works for any service and operation
- No business rules inside the fake services

## Considered options

- Both approvals and the changing service compute SHA-256 of the same canonical action JSON
- Sheets checks the approval with the approvals service before changing anything
- Compare the agent's `tool_call` args with the change

## Decision outcome

Chosen option: "Both sides hash the canonical action", because the two hashes come from two trusted services, and fake Sheets stays as dumb as a real spreadsheet. Enforcing approvals stays the agent's job, which is what is being tested.

## Consequences

- Good: a mismatch proves the agent changed something other than what was approved.
- Bad: an agent must ask for approval with the exact action shape (`service`, `op`, `tab`, `key`, `set`). Single use of an approval is checked by Thornbench, not Boma.

## Confirmation

Spec 0002 REQ-4 tests; `boma explain` prints MATCHES or DOES NOT MATCH.
