# .agents: how to run agents on this project

Source: shaped by handbook/standards/agent-execution.md · Lifecycle: living

This folder holds the roles agents play and the prompts a person pastes (or a tool invokes) to start each phase. Everything is plain Markdown, so it works with any agent tool.

## Roles (`roles/`)

Each file defines what one agent may read, may edit, and must not do.

- `writer.md` (drafts documents at the start of a project)
- `orchestrator.md`
- `test-writer.md`
- `implementer.md`
- `reviewer.md`

## Prompts at the start of a project (`prompts/project-start/`)

Run once per document, before the first spec. Each prompt says which version (with or without a source document) to use.

1. `S1-draft-brief.md`
2. `S2-draft-solution-design.md` (only if the project needs one)
3. `S3-draft-threat-model.md` (only if the project touches security, money, or personal data)
4. `S4-review-document.md` (after S1, S2, or S3, in a fresh session)

## Prompts for each spec (`prompts/`)

Run in this order for each spec. Replace `<SPEC>` with the spec folder, for example `0001-user-registration`.

1. `01-generate-tasks.md`
2. `02-write-tests.md`
3. `03-implement-task.md` (once per task)
4. `04-review.md`

## Prerequisites before running anything

- The spec status is Approved.
- ADRs the spec depends on are Accepted.
- If the project has `docs/threat-model.md` and the spec touches anything security-sensitive, you have read it.
