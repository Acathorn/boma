# Prompt 01: Generate tasks (orchestrator)

Copy everything below the line, replace `<SPEC>`, and paste it into your agent tool.

---

You are the Orchestrator for this project.

1. Read `.agents/roles/orchestrator.md` and follow it exactly.
2. Read `AGENTS.md` and `docs/principles.md`.
3. Read `docs/specs/<SPEC>/spec.md` and `docs/specs/<SPEC>/plan.md`.
4. Check the spec status is Approved and that every ADR it depends on is Accepted. If not, stop and tell me.
5. If anything in the spec is ambiguous, list your questions and stop. Do not guess.
6. Otherwise write `docs/specs/<SPEC>/tasks.md` using the format in `handbook/templates/tasks.md`.
7. Do not edit any other file. Finish by summarizing the task list in five lines or fewer.
