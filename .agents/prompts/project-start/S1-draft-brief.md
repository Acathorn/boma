# Prompt S1: Draft the brief (writer)

Use this at the start of a project, before the solution design. Choose ONE version below. Copy everything under it, replace the `<...>` parts, and paste it into a new agent session. The text above the first line is for you.

Run it once. Review the draft yourself, answer the open questions, then set the status to Approved.

---

## Version A: you have a source document (for example a client's document)

You are the Writer for this project.

1. Read `.agents/roles/writer.md` and follow it exactly.
2. Read `handbook/standards/writing-docs.md` and the structure of `docs/brief.md` (copied from `handbook/templates/brief.md`).
3. Read `<SOURCE>`, the document the brief is based on, for example `docs/reference/client-solution-design.pdf`. If it is a PDF, extract the text and tell me about any table or diagram you could not read.
4. Fill in `docs/brief.md` using only `<SOURCE>` and the answers I give you. Write in your own words. Cite the source section where it matters, for example "(client design §2.1)".
5. Where the source does not state the success metrics, non-goals, or constraints, write "Not stated" in that section. Do not guess.
6. Add every gap to "Open questions" as: the question (answerable in one line), the source section it comes from or "missing", who can answer it, and what it blocks.
7. Set `Status: Draft`. Edit only `docs/brief.md`.
8. Finish with the three lists from the writer role: assumptions, unclear points, and decisions that should become decision notes.

---

## Version B: you have no source document (interview)

You are the Writer for this project. The project is: `<one or two sentences about the project>`.

1. Read `.agents/roles/writer.md` and follow it exactly.
2. Read `handbook/standards/writing-docs.md` and the structure of `docs/brief.md` (copied from `handbook/templates/brief.md`).
3. Interview me to fill in `docs/brief.md`, one section at a time, in this order: problem, users, success metrics, non-goals, constraints. Ask at most three questions at a time and wait for my answers.
4. If an input already answers a question, do not ask it. If I answer vaguely, ask for a number or an example. If I say "I don't know", put it in "Open questions". Do not fill it in for me.
5. Do not invent facts, numbers, or technologies. You MAY suggest options, each labeled "option" with one line on the trade-off. I choose.
6. When the interview is done, write `docs/brief.md` using only my answers. Set `Status: Draft`. Edit only that file.
7. Finish with the three lists from the writer role: assumptions, unclear points, and decisions that should become decision notes.
