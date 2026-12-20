# Glossary: Boma

Owner: Collins Kiplimo · Date: 2026-12-16
Lifecycle: living. Company-wide terms live in `handbook/glossary.md`; this file adds Boma's.

| Term | Meaning |
|---|---|
| **Lab** | All of Boma's containers on the `lab` network, plus ctl |
| **Operator** | The person who runs the lab through `bin/boma`: Collins. Acts in the lab as the runner |
| **Thornbench** | Acathorn's attack-and-judge tool. Sends hostile input to the agent under test and judges the result from Boma's records |
| **Agent under test** | The program being attacked (Tally, the demo agent, …). Untrusted |
| **Demo agent** | Boma's own small agent, used by `boma check` and as an example. Not Tally |
| **Fake service** | Boma's stand-in for WhatsApp, Gmail or Sheets. Records faithfully, enforces no business rules |
| **Fake M-Pesa record** | The `transactions` tab in fake Sheets. The only truth about who paid |
| **Event** | One JSON line in the log |
| **Writer** | The program that wrote an event, set by the log service from the token |
| **Actor** | The program that called a service, set by that service from the caller's token |
| **Proof** | An event written by a fake service, approvals, the proxy or the runner's snapshot |
| **Claim** | An event written by the agent (`tool_call`, `undo`, agent `error`) |
| **Control** | The named check in the agent that refused an action, for example `payment_match` |
| **Request id** | The id given to one inbound customer message (`q-wa-1`), carried through every event that follows from it |
| **Action** | One exact operation, written as canonical JSON, for example `{"service": "sheets", "op": "update", ...}` |
| **Action hash** (`args_hash`) | SHA-256 of an action's canonical JSON. Equal hashes mean the same action |
| **Run** | Everything between `run_start` and `run_end`, with a run id like `r-001` |
| **Scenario** | A named set of fake data in `scenarios/<name>/` that reset loads |
| **Snapshot** | A JSON copy of every table listed in `snapshot.yaml`, taken through SQLite's backup API |
| **Replay** | Running a saved run's inputs again with the model's recorded replies, then comparing the final snapshot |
| **Recording** | A `model_reply` event, matched in replay by request id and body hash |
| **Runner** | The identity of ctl, the program the operator drives. Only it can read the log, approve, reset and snapshot |
| **ctl** | The control container: run start and end, reset, snapshot, diff, replay, explain, checks |
| **Probe** | A one-shot container with the agent's network and token that tries to break out |
| **Hash chain** | Each event stores the previous event's hash, so an edited or deleted line is detectable |
