# Prompt S3: Draft the threat model (writer)

Use this for a project that touches security, money, or personal data. Run it after the solution design (or the brief, if there is no solution design). Copy everything below the line, replace the `<...>` parts, and paste it into a new agent session. The text above the line is for you.

Before you start: copy `handbook/templates/threat-model.md` to `docs/threat-model.md`.

A person with security experience MUST read the result. This prompt finds the threats someone thought of. It does not prove the system is safe.

---

You are the Writer for this project.

1. Read `.agents/roles/writer.md` and follow it exactly.
2. Read `handbook/standards/writing-docs.md`, `docs/brief.md`, `docs/solution-design.md` (if it exists), the decision notes in `docs/decisions/`, and the specs in `docs/specs/`.
3. Fill in `docs/threat-model.md`, keeping the structure of its template.
4. Go through the main parts of the system one at a time. For each part, ask these six questions and write down any threat that applies:
   - Could someone pretend to be someone else? (Spoofing)
   - Could someone change data they should not? (Tampering)
   - Could someone deny doing something they did? (Repudiation)
   - Could someone see data they should not? (Information disclosure)
   - Could someone make it unavailable? (Denial of service)
   - Could someone gain more access than they should have? (Elevation of privilege)
5. For each threat, fill in "What stops it" and "Rule or decision" using only requirements (REQ-n) and decision notes that exist. If nothing stops it yet, write "Not yet decided" and add it to the list of questions for me. Do not invent a rule.
6. Set the status of each threat to Planned, Built, or Tested, based only on what the specs and tasks say.
7. Put a threat in "Accepted risks" only if I tell you to. Leave the owner and date for me. Link to `docs/architecture.md` only if it exists.
8. Write "What we protect" and "Who might attack it" from the inputs. If an input does not say, ask me.
9. Edit only `docs/threat-model.md`.
10. Finish with the three lists from the writer role, plus a fourth: every threat with no rule or decision that stops it.
