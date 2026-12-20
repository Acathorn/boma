# Prompt S2: Draft the solution design (writer)

Use this after the brief and before the first spec. Only for a project that needs a solution design (several parts, teams, or integrations). Choose ONE version below. Copy everything under it, replace the `<...>` parts, and paste it into a new agent session. The text above the first line is for you.

Before you start: write the brief (prompt S1), then copy `handbook/templates/solution-design.md` to `docs/solution-design.md` if the file does not exist yet. You MAY run this while some brief questions are still open. Questions that block the design must be answered before you set the status to Agreed.

The agent replaces the comment block of the template and any other `<!-- -->` comments, and changes the status line to `Status: Draft`.

---

## Version A: you have a source document (for example a client's solution design)

You are the Writer for this project.

1. Read `.agents/roles/writer.md` and follow it exactly.
2. Read `handbook/standards/writing-docs.md`, `docs/brief.md`, and `<SOURCE>`, the source document, for example `docs/reference/client-solution-design.pdf`. If it is a PDF, extract the text and tell me about any table or diagram you could not read.
3. Fill in `docs/solution-design.md`, keeping the structure of its template. Use only the brief, `<SOURCE>`, the decision notes in `docs/decisions/`, the glossary, any specs that exist, and answers I give you. State in the design which of these are fixed facts (Accepted decision notes, Approved specs) and which are proposals (Draft or Proposed ones).
4. Cite the source section for statements that come from `<SOURCE>`, for example "(client design §4.2)". Do not copy long passages. Link to the brief for goals instead of repeating them.
5. Anything the inputs do not give goes under "Risks and unknowns", with the matching open question from the brief. Leave the owner and decide-by date for me.
6. If the brief and `<SOURCE>` disagree, do not choose. List the conflict under "Risks and unknowns".
7. Every quality need must be checkable: a number or a clear yes or no.
8. Make the feature list names only, in a sensible build order. Do not write specs.
9. Set `Status: Draft`. If you cannot fill a section, keep its heading and write "Unknown: see Risks and unknowns" under it. Keep the design to about 150 lines or 1,200 words (tables count). Edit only `docs/solution-design.md`.
10. Check at the end:
    - every section of `<SOURCE>` is either reflected in the design or listed as deliberately left out
    - every kind of user or system named in the brief appears under Context
    - every date, status, and "written before or after" claim in the design is true today
    - the brief has gaps the design depends on (for example a metric with no number): list them for me
11. Finish with the three lists from the writer role: assumptions, unclear points, and decisions that should become decision notes.

---

## Version B: you have no source document (interview)

You are the Writer for this project.

1. Read `.agents/roles/writer.md` and follow it exactly.
2. Read `handbook/standards/writing-docs.md`, `docs/brief.md`, the glossary, any decision notes in `docs/decisions/`, and any specs in `docs/specs/`.
3. If an input already answers a question, do not ask it. Interview me to fill in `docs/solution-design.md`, one section at a time, in this order: context, quality needs, constraints, main parts, main flows, data, security, deployment, risks and unknowns, feature list. Ask at most three questions at a time and wait for my answers. If I told you I cannot answer (for example this is an unattended run), write from the inputs only and put everything else under "Risks and unknowns".
4. Challenge vague answers. Ask for a number, or what happens when something fails.
5. If I say "I don't know", record it under "Risks and unknowns". Do not fill it in for me.
6. Do not invent facts, numbers, or technologies. When a choice is open, you MAY give options, each labeled "option" with one line on the trade-off. I choose.
7. When the interview is done, write `docs/solution-design.md` using only my answers and the brief. Set `Status: Draft`. Keep it to about 150 lines or 1,200 words (tables count). Leave the owner and decide-by cells of the risks table empty for me. Cite inputs like this: "(ADR 0005)", "(spec 0001 REQ-4)", "(brief)". Link to `docs/architecture.md` and `docs/threat-model.md` only if they exist; if not, say so. Edit only that file.
8. Finish with the three lists from the writer role: assumptions, unclear points, and decisions that should become decision notes.
