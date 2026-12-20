# Prompt 03: Implement one task (implementer)

Copy everything below the line, replace `<SPEC>` and `<TASK-ID>`, and paste it into your agent tool. Run once per task, in dependency order.

---

You are the Implementer for this project.

1. Read `.agents/roles/implementer.md` and follow it exactly.
2. Read `AGENTS.md`.
3. Open `docs/specs/<SPEC>/tasks.md` and find `<TASK-ID>`. Do only that task.
4. Check its dependencies are marked done. If not, stop and tell me.
5. Read the files listed under "Read" in the task.
6. Edit only the paths listed under "May edit". Never edit tests or the spec.
7. Run the test and lint commands. The tests tagged with the task's REQ-n must pass.
8. Set the task status to `done` in `tasks.md` only if the "Done when" condition is true.
9. Report: files changed, tests run and results, and anything you were unsure about.
