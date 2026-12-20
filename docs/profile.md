# Project profile: Boma

Profile: Solo
Declared: 2026-12-16 · Owner: Collins Kiplimo · Next review: 2027-03-16
Lifecycle: living. Governed by `handbook/standards/project-profiles.md`.
Source: every starter file copied from `handbook/templates/` @ handbook 0.4.0.

This project uses the Solo profile because it has one engineer (Collins), who uses AI agents, and never accepts outside contributions. The repository is private until Mon 2027-01-04, then public to view only. It is not, and will not become, open source (ADR 0008).

## Deferred

| Practice or document | Why skipped | Revisit when |
|---|---|---|
| `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `GOVERNANCE.md`, open-source `LICENSE`, contributor sign-off | Open-source practices; Boma takes no contributions and grants no reuse (ADR 0008) | Only if Boma ever accepts contributions; then follow `handbook/standards/profile-transitions.md` in full first |
| PR policy check | Optional for Solo | A second engineer joins |
| Issue templates | Optional for Solo | A second engineer joins |
| Staging deploy ("deployed to staging and smoke-tested" in the definition of done) | Boma is a local lab, not a deployed service. `bin/boma verify` on the Ubuntu laptop is the smoke test | Never, unless Boma is hosted |

The solution design and the threat model are written: Boma has several parts and is a security tool (`docs/solution-design.md`, `docs/threat-model.md`).

## Exceptions

- **The "repository will be public" transition trigger** (`handbook/standards/profile-transitions.md`) is not followed. From 2027-01-04 the repository is public to view only and stays Solo. Before it goes public, the safety steps in `docs/runbooks/make-public.md` MUST be done. See `docs/decisions/0008-public-view-only-stays-solo.md`.
- **Spec before code** (principle 1) was not followed for the v1 build on 2026-12-16: specs 0001–0006 were written on the same day as the code to meet the plan's two-day deadline. Collins approved the specs on 2026-12-20, after the planned review date of 2026-12-17. See `docs/decisions/0007-v1-specs-written-with-the-code.md`.

## History

| Date | Profile | Reason |
|---|---|---|
| 2026-12-16 | Solo | Project start. One engineer, private repository |
| 2027-01-04 (planned) | Solo | Repository becomes public to view only; profile unchanged (ADR 0008) |
