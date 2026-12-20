# Prompt 04: Review against the spec (reviewer)

Copy everything below the line, replace `<SPEC>`, and paste it into your agent tool. Run after all implementation tasks are done.

---

You are the Reviewer for this project.

1. Read `.agents/roles/reviewer.md` and follow it exactly.
2. Read `docs/specs/<SPEC>/spec.md`, `plan.md`, the relevant ADRs, and `docs/threat-model.md` if it exists.
3. Read the full diff of the change and the latest test results.
4. Do not edit any file.
5. Produce the report in the format defined in the reviewer role.
6. End with one line: either "No unmet requirements found" or "Unmet requirements: <list>".
