# Runbook: Make the repository public to view

Owner: Collins Kiplimo · Last tested: not yet (planned 2026-12-28 to 2027-01-04)
Lifecycle: living (MUST be re-tested after any change to the system it describes)

This runbook lists the steps that MUST be done before the Boma repository becomes public to view on Mon 2027-01-04, as decided in `docs/decisions/0008-public-view-only-stays-solo.md`. Boma stays Solo and takes no contributions.

## When to use this

Once, before switching the GitHub repository from private to public. Run it again if the repository was ever made private and is being opened again.

## Before you start

- Access required: admin on the GitHub repository; the Ubuntu laptop with the full clone.
- Information required: an email address for security reports (a company address, not a personal one).

## Steps

1. **Mon 2026-12-28: scan the full history for secrets.** Run `gitleaks git --redact .` (or `gitleaks detect` on older versions) in the repository. Expected result: no leaks found. Anything found: rotate it, then rewrite the history or publish from a fresh history.
2. **Mon 2026-12-28: scan the history for real data.** Run `git log -p | grep -nE '\+2547[0-9]{8}|@gmail\.com|@yahoo\.com'` and review every match. Expected result: only the fake `+2547000000NN` numbers and `@example.test` addresses.
3. **Tue 2026-12-29: remove internal-only references.** Search for `Desktop/Acathorn`, `handbook/`, `acathorn_plan`, client names and personal emails: `grep -rnE 'Desktop/|acathorn_plan|@gmail' --exclude-dir=.git .`. Rewrite or remove each match that a visitor shouldn't see. Expected result: nothing internal remains, and links to the handbook are plain text, not paths.
4. **Tue 2026-12-29: add `LICENSE`.** One paragraph: "Copyright (c) 2026 Collins Kiplimo. All rights reserved. This code is shared for viewing only. No licence is granted to use, copy, modify or distribute it." Expected result: GitHub shows the file in the sidebar.
5. **Tue 2026-12-29: update `README.md`.** Add a section "Contributions": "This is a one-person project. It does not accept contributions; pull requests will be closed. To report a security problem, see SECURITY.md."
6. **Tue 2026-12-29: add `SECURITY.md`.** It names the private reporting path: GitHub's "Report a vulnerability" (private vulnerability reporting) or the security email, a response time you can keep, and a request not to open public Issues for security problems.
7. **Wed 2026-12-30: check that CI is green on `main`.** Tests, lint, traceability and the secret scan all pass. Expected result: green.
8. **Thu 2026-12-31: clean-folder test.** Clone the repository into a new folder and follow only the README. Expected result: `bin/boma verify` passes.
9. **Mon 2027-01-04: make it public.** On GitHub: Settings → General → Danger Zone → Change visibility → Public. Then turn on private vulnerability reporting (Settings → Code security). Expected result: the repository page is visible when logged out.
10. **Mon 2027-01-04: record it.** Add a `CHANGELOG.md` line and change the planned history row in `docs/profile.md` to done.

## How to confirm it worked

Logged out, the repository shows the README, `LICENSE` (all rights reserved) and `SECURITY.md`, and a fresh secret scan of the public repository finds nothing.

## If it did not work

- A secret is found after going public: rotate it at once, make the repository private again, rewrite the history, and run this runbook again from step 1. Treat it as an incident (`handbook/standards/branching-and-commits.md` rule 8).
- Someone opens a pull request: close it with a link to the README's "Contributions" section.
