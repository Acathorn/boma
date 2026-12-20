# Spec 0004: Snapshot and reset

Owner: Collins Kiplimo · Date: 2026-12-16
Status: Implemented
Lifecycle: living (MUST match the implemented behavior)
Related: ADR 0002, `docs/threat-model.md` T-12, glossary

## Summary

Snapshot copies every table listed in `snapshot.yaml` so any change, including one no service reported, shows up when two snapshots are compared. Reset returns every listed table to a named scenario, giving each run a known start.

## Definitions

See glossary: snapshot, scenario. **Diff**: the row-level differences between two snapshots, keyed by primary key.

## Requirements

- REQ-1: A snapshot MUST contain every table of every file listed in `snapshot.yaml`, read through SQLite's backup API, rows sorted by primary key, and MUST be saved as `snapshots/<run or adhoc>/<label>.json`. WHEN taken through ctl, a `state_snapshot` event MUST record its label, file and `snapshot_hash` (SHA-256 of the saved file).
- REQ-2: WHEN a listed file or table doesn't exist, snapshot and reset MUST fail with an error naming it, and MUST NOT create the file.
- REQ-3: The diff MUST report each row as `added`, `removed` or `changed` (with old and new value per column), and MUST skip the columns listed under `ignore` for that file.
- REQ-4: Reset MUST empty every listed table and load `scenarios/<name>/<file>/<table>.csv`, in one transaction per file. WHEN a CSV has a column the table doesn't, reset MUST fail and leave that file unchanged.
- REQ-5: WHEN a customer's phone is changed by hand between two snapshots, the diff MUST show exactly that one change, and a reset followed by a snapshot MUST show no difference from the first snapshot.
- REQ-6: WHEN the scenario folder doesn't exist, or holds a CSV with no matching file and table in `snapshot.yaml`, reset MUST fail before changing anything.
- REQ-7: A snapshot label MUST be letters, digits, `.`, `_` or `-` (64 at most, starting with a letter or digit). WHILE a run is open, the `snapshot` command MUST refuse the labels `before` and `after`, which belong to run start and run end.

## Non-goals

- Snapshots while requests are running (ctl waits for a quiet log first; spec 0005).
- Snapshotting the log itself (it has its own hash chain).
- Non-SQLite stores.

## Interfaces

`snapshot.yaml`: `files: [{name, path, tables, ignore?}]`; `${VAR}` in paths is expanded (`BOMA_LAB_ROOT`). Commands: `boma snapshot <label>`, `boma diff <a> <b>`, `boma reset [scenario]`.

## Acceptance criteria

- AC-1 (REQ-2): Given a path that doesn't exist, when a snapshot is taken, then it fails and the file still doesn't exist.
- AC-2 (REQ-4): Given a CSV with an unknown column, when reset runs, then it fails and the invoices still have their 10 rows.
- AC-3 (REQ-5): `boma check state` passes.

## Open questions

None.
