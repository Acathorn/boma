# 0007: v1 specs written on the same day as the code

Status: Accepted
Date: 2026-12-16 · Deciders: Collins Kiplimo
Lifecycle: append-only (never rewrite after Accepted; supersede instead)

## Context and problem statement

Principle 1 says no code before an Approved spec. Boma v1 had to be done in two days (Dec 16–17) so that Tally and Thornbench could start on time, and the design existed only in `acathorn/projects/boma.md`.

## Decision drivers

- The plan's deadline (Boma done on Dec 17)
- Not losing the traceability the handbook requires

## Considered options

- Write specs 0001–0006 and the code together on Dec 16, keep the specs `Draft`, and approve or change them at the Dec 17 review
- Write and approve every spec first, then build (misses the deadline)

## Decision outcome

Chosen option: "Specs and code together, specs reviewed on Dec 17", because it keeps the deadline and still ties every REQ to a test before anything is called done.

## Consequences

- Good: every REQ has a test today; the review compares code against written requirements.
- Bad: the specs describe what was built and weren't checked first, so the review must read them critically, not as a formality.

## Confirmation

On 2026-12-17 each spec is set to Approved, then Implemented, or is changed along with the code. From spec 0007 onward, the spec comes first.
