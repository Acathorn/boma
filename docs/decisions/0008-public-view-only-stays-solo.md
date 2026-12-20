# 0008: Public to view only, and the project stays Solo

Status: Accepted
Date: 2026-12-16 · Deciders: Collins Kiplimo
Lifecycle: append-only (never rewrite after Accepted; supersede instead)

## Context and problem statement

From Mon 2027-01-04 the Boma repository will be public so people can see it. Boma will never accept outside contributions and will never be open source. `handbook/standards/profile-transitions.md` lists "The repository will be public" as a trigger to move to the Open source profile, and the handbook has no profile for a public, view-only, one-person project. Under `handbook/standards/project-profiles.md` rule 4, a project that skips a required practice must record the exception in a decision note.

## Decision drivers

- People can read the code; nobody else writes it
- No duty to triage, review or govern contributions
- No accidental grant of rights to reuse the code
- Making the repository public must not expose secrets, real data or internal-only material
- Stay within the handbook by writing the exception down, not by skipping it silently

## Considered options

- Stay Solo while public; do the safety steps of the open-source checklist and skip the contributor steps
- Move to the Open source profile as the trigger says (licence, CONTRIBUTING, governance, two maintainers, contributor sign-off)
- Keep the repository private

## Decision outcome

Chosen option: "Stay Solo while public", because Boma has one engineer and no contributors, so the Open source profile's coordination practices would govern nobody. The checklist's safety steps still apply, because a public repository exposes the full history.

Before the repository goes public, these MUST be done (tracked in `docs/runbooks/make-public.md`):

1. Check the full git history for secrets, tokens, internal URLs and personal data, and rotate anything found. If the history is not safe, publish from a fresh history (open-source checklist step 2).
2. Remove or rewrite internal-only references in docs and comments (step 3).
3. Add a `LICENSE` file that reserves all rights and says the code is shared for viewing only (replaces step 4).
4. State in `README.md` that contributions are not accepted and pull requests will be closed.
5. Add `SECURITY.md` with a private way to report a vulnerability (part of step 6; Boma is a security tool, so outside reports are likely).
6. Keep CI, the traceability check and the secret scan running (part of step 10).

Not done, because no one contributes: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `GOVERNANCE.md`, contributor sign-off (DCO or CLA), proposal Issue templates, contributor labels, CODEOWNERS, required maintainer approval, and the AI-assisted contribution policy.

## Consequences

- Good: the code is visible as proof of work; no contribution or governance work; every reuse right stays reserved.
- Bad: the repository is public while the handbook's trigger says "Open source"; this note is the record of why. Visitors may still open Issues or pull requests; the README tells them pull requests will be closed.
- The handbook may need a "public, view-only Solo" rule if other projects follow this pattern. That is a handbook change, decided in the handbook.

## Confirmation

- `docs/profile.md` lists this exception.
- Before 2027-01-04, every step in `docs/runbooks/make-public.md` is ticked.
- If Boma ever accepts a contribution, this note is superseded first and the full Open source checklist is done before the first merge.
