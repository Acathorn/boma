# Principles: Boma

Owner: Collins Kiplimo · Date: 2026-12-16
Lifecycle: living, changes rarely. These are the project's "house rules".

These principles constrain every spec, plan, and task. A plan that breaks one MUST be changed, or MUST come with an ADR explaining the exception.

1. **Spec before code.** No implementation starts without an Approved spec.
2. **Tests judge the code.** Tests are written from the spec, by a role that does not write the implementation.
3. **Docs match reality.** A change that alters behavior updates the spec in the same pull request.
4. **No secrets in text.** Passwords, tokens, and keys MUST NOT appear in code, docs, logs, or images.
5. **Proof, not claims.** Only a record written by a fake service, the approvals service, the proxy or a snapshot counts as proof of what happened. Anything the agent writes is a claim.
6. **The agent can't touch the evidence.** No change may give the agent's token or network a way to read, change or delete the log, snapshots or reset.
7. **Fail loudly.** A missing file, table, recording or log write is an error with a reason, never an empty result or a silent skip.
8. **Fake data only.** No real person, account, key or client file ever enters the lab.
