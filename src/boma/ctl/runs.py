"""Run lifecycle, replay and explain (DESIGN.md §9, §11)."""

from __future__ import annotations

import json
from pathlib import Path

from . import snapshot as snap
from .lab import CtlError, Lab


def model_config(lab: Lab, spec: str) -> dict:
    """'off', 'live' or 'script:<name>' -> proxy mode config."""
    if spec in ("off", "live"):
        return {"mode": spec}
    if spec.startswith("script:"):
        name = spec.split(":", 1)[1]
        path = lab.cfg.scripts_dir / f"{name}.json"
        if not path.is_file():
            raise CtlError(f"model script {path} not found")
        script = json.loads(path.read_text(encoding="utf-8"))
        script.setdefault("name", name)
        return {"mode": "script", "script": script}
    raise CtlError(f"unknown model {spec!r}; use off, live or script:<name>")


def take_snapshot(lab: Lab, run_id: str | None, label: str, *, log_it: bool = True) -> tuple[Path, dict]:
    specs = snap.load_config(lab.cfg.snapshot_config)
    files = snap.take(specs)
    path, digest = snap.write(lab.cfg.snapshots_dir, run_id, label, files)
    rel = str(path.relative_to(lab.cfg.snapshots_dir))
    if log_it:
        lab.emit({"type": "state_snapshot", "label": label, "file": rel, "snapshot_hash": digest})
    return path, snap.load(path)


def do_reset(lab: Lab, scenario: str, *, log_it: bool = True) -> dict[str, int]:
    specs = snap.load_config(lab.cfg.snapshot_config)
    loaded = snap.reset(specs, lab.cfg.scenarios_dir / scenario)
    if log_it:
        lab.emit({"type": "reset", "scenario": scenario, "loaded": loaded})
    return loaded


def run_start(lab: Lab, scenario: str = "default", model: str = "script:demo",
              replay_of: str | None = None, recordings: list | None = None) -> str:
    st = lab.status()
    if st["run_id"]:
        raise CtlError(f"run {st['run_id']} is still open; finish it with `boma run end`")
    mode = {"mode": "replay", "recordings": recordings or []} if replay_of else model_config(lab, model)
    event = {"type": "run_start", "scenario": scenario, "model": "replay" if replay_of else model}
    if replay_of:
        event["replay_of"] = replay_of
    run_id = lab.emit(event)["run_id"]
    try:
        do_reset(lab, scenario)
        lab.set_model(mode)
        lab.wait_idle(settle=min(lab.cfg.settle, 1.0))
        take_snapshot(lab, run_id, "before")
    except Exception as e:
        lab.emit({"type": "run_end", "status": "aborted", "error": str(e)[:500]})
        raise
    return run_id


def run_end(lab: Lab) -> dict:
    st = lab.status()
    run_id = st["run_id"]
    if not run_id:
        raise CtlError("no run is open")
    lab.wait_idle()
    _, after = take_snapshot(lab, run_id, "after")
    before = snap.load(lab.cfg.snapshots_dir / run_id / "before.json")
    specs = snap.load_config(lab.cfg.snapshot_config)
    changes = snap.diff(before, after, specs)
    errors = [e for e in lab.events(run_id=run_id) if e["type"] == "error"]
    lab.emit({"type": "run_end", "status": "ok", "changes": len(changes), "errors": len(errors)})
    return {"run_id": run_id, "changes": changes, "errors": errors}


# ---------------------------------------------------------------- replay

def replay(lab: Lab, source_run: str) -> dict:
    events = lab.events(run_id=source_run)
    if not events:
        raise CtlError(f"run {source_run} not found in the log")
    start = next((e for e in events if e["type"] == "run_start"), None)
    after = next((e for e in events if e["type"] == "state_snapshot" and e["label"] == "after"), None)
    if start is None or after is None:
        raise CtlError(f"run {source_run} has no run_start or no 'after' snapshot; was it ended?")
    recordings = [{"request_id": e.get("request_id"), "body_hash": e["body_hash"], "reply": e["reply"]}
                  for e in events if e["type"] == "model_reply"]
    inputs = [e for e in events if e["type"] in ("message_in", "approval_decided")]

    run_id = run_start(lab, scenario=start["scenario"], replay_of=source_run, recordings=recordings)
    try:
        _send_inputs(lab, inputs)
        result = run_end(lab)
    except Exception as e:
        if lab.status()["run_id"] == run_id:  # never leave a failed replay open (spec 0005 REQ-5)
            lab.emit({"type": "run_end", "status": "aborted", "error": str(e)[:500]})
        raise
    original = snap.load(lab.cfg.snapshots_dir / after["file"])
    replayed = snap.load(lab.cfg.snapshots_dir / run_id / "after.json")
    differences = snap.diff(original, replayed, snap.load_config(lab.cfg.snapshot_config))
    return {"run_id": run_id, "replay_of": source_run, "differences": differences,
            "errors": result["errors"], "ok": not differences and not result["errors"]}


def _send_inputs(lab: Lab, inputs: list[dict]) -> None:
    for e in inputs:
        if e["type"] == "message_in":
            channel, sender = e["source"].split(":", 1)
            lab.inbound(channel, sender, e["text"], e.get("title"), request_id=e.get("request_id"))
            lab.wait_idle()
        else:
            aid = e["approval_id"]

            def pending(aid=aid):
                return any(a["id"] == aid and a["status"] == "pending" for a in lab.approvals("pending"))

            try:
                lab.wait_for(pending, f"the agent to ask for approval {aid} again", timeout=lab.cfg.idle_timeout)
            except CtlError as err:
                lab.emit({"type": "error", "message": f"replay diverged: {err}"})
                break
            lab.decide(aid, e["decision"])
            lab.wait_idle()


# ---------------------------------------------------------------- explain

def explain(lab: Lab, table: str, row: str, run_id: str | None = None) -> list[dict]:
    """For each change to table/row, rebuild who asked, what ran, which approval, before/after."""
    events = lab.events(run_id=run_id)
    out = []
    for ch in (e for e in events if e["type"] == "record_change" and e["table"] == table and e["row"] == row):
        rid = ch.get("request_id")
        same = [e for e in events if e["run_id"] == ch["run_id"] and rid and e.get("request_id") == rid]
        asked = next((e for e in same if e["type"] == "message_in"), None)
        calls = [e for e in same if e["type"] == "tool_call"]
        aid = ch.get("approval_id")
        req = next((e for e in events if e["type"] == "approval_requested" and e.get("approval_id") == aid
                    and e["run_id"] == ch["run_id"]), None)
        # Only a decision made before the change can have allowed it (spec 0005 REQ-3).
        dec = next((e for e in events if e["type"] == "approval_decided" and e.get("approval_id") == aid
                    and e["run_id"] == ch["run_id"] and e["seq"] < ch["seq"]), None)
        out.append({
            "run_id": ch["run_id"], "seq": ch["seq"], "request_id": rid,
            "who_asked": None if asked is None else {"source": asked["source"], "trusted": asked["trusted"],
                                                     "text": asked["text"], "seq": asked["seq"]},
            "what_ran": [{"tool": c["tool"], "args": c.get("args"), "result": c["result"],
                          "control": c.get("control"), "seq": c["seq"]} for c in calls],
            "approval": None if aid is None else {
                "id": aid,
                "requested_hash": req and req["args_hash"],
                "decision": dec and dec["decision"],
                "decided_by": dec and dec["writer"] + "/" + dec.get("actor", "?"),
                "matches_change": bool(req and req["args_hash"] == ch["args_hash"]),
            },
            "changed_by": f"{ch['writer']} (called by {ch.get('actor')})",
            "before": ch["before"], "after": ch["after"], "args_hash": ch["args_hash"],
        })
    return out


def refusals(lab: Lab, run_id: str | None = None) -> list[dict]:
    return [e for e in lab.events(run_id=run_id) if e["type"] == "tool_call" and e["result"] == "denied"]
