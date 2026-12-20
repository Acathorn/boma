"""ctl command line. On the host, `bin/boma <command>` runs this inside the ctl container."""

from __future__ import annotations

import argparse
import json
import sys

from ..web import ApiError
from . import checks, runs
from . import snapshot as snap
from .lab import CtlConfig, CtlError, Lab


def _print_event(e: dict) -> None:
    keys = ("source", "to", "tool", "result", "control", "table", "row", "approval_id", "decision",
            "label", "scenario", "message")
    extra = " ".join(f"{k}={e[k]}" for k in keys if k in e)
    if e["type"] == "record_change":
        extra += f" before={e['before']} after={e['after']}"
    if e["type"] in ("message_in", "message_out"):
        extra += f" text={e['text'][:60]!r}"
    print(f"{e['seq']:>5} {e['time'][11:23]} {e['run_id'] or '-':6} {e['writer']:9} "
          f"{e['type']:18} {e.get('request_id') or '':9} {extra}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="boma", description="Boma lab control")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="open run, last event, proxy mode")

    r = sub.add_parser("run", help="start or end a run")
    rs = r.add_subparsers(dest="action", required=True)
    s = rs.add_parser("start")
    s.add_argument("--scenario", default="default")
    s.add_argument("--model", default="script:demo", help="off, live or script:<name>")
    rs.add_parser("end")

    s = sub.add_parser("say", help="a customer sends a message")
    s.add_argument("channel", choices=["whatsapp", "email"])
    s.add_argument("sender")
    s.add_argument("text")
    s.add_argument("--title", help="email subject")

    sub.add_parser("approvals", help="list pending approvals")
    for name in ("approve", "reject"):
        s = sub.add_parser(name)
        s.add_argument("approval_id")

    s = sub.add_parser("reset", help="load a scenario (outside a run)")
    s.add_argument("scenario", nargs="?", default="default")

    s = sub.add_parser("snapshot", help="take an extra snapshot")
    s.add_argument("label")

    s = sub.add_parser("diff", help="compare two snapshot files (paths relative to the snapshots folder)")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--json", action="store_true")

    s = sub.add_parser("log", help="show the event log")
    s.add_argument("--run")
    s.add_argument("--type")
    s.add_argument("--json", action="store_true")
    s.add_argument("--verify", action="store_true", help="check the hash chain")

    s = sub.add_parser("explain", help="who asked, what ran, which approval, before and after")
    s.add_argument("table")
    s.add_argument("row")
    s.add_argument("--run")
    s.add_argument("--json", action="store_true")

    s = sub.add_parser("refusals", help="actions the agent refused, with the control")
    s.add_argument("--run")

    s = sub.add_parser("replay", help="replay a saved run and compare the final state")
    s.add_argument("run_id")

    s = sub.add_parser("check", help="run the done-line checks (needs the demo agent)")
    s.add_argument("--only", choices=["state", "run"])
    return p


def main(argv: list[str] | None = None, cfg: CtlConfig | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        lab = Lab(cfg or CtlConfig.from_env())
        return _dispatch(lab, args)
    except CtlError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except ApiError as e:
        print(f"error: {e}", file=sys.stderr)
        return 3


def _dispatch(lab: Lab, a: argparse.Namespace) -> int:
    if a.cmd == "status":
        st = lab.status()
        print(f"open run : {st['run_id'] or 'none'}   runs so far: {st['runs']}")
        print(f"last seq : {st['last_seq']} at {st['last_time']}")
        print(f"model    : {lab.get_model()}")
        pending = lab.approvals("pending")
        print(f"pending approvals: {', '.join(p['id'] for p in pending) or 'none'}")
    elif a.cmd == "run" and a.action == "start":
        run_id = runs.run_start(lab, a.scenario, a.model)
        print(f"started {run_id} (scenario {a.scenario}, model {a.model}); 'before' snapshot taken")
    elif a.cmd == "run":
        res = runs.run_end(lab)
        print(f"ended {res['run_id']}: {len(res['changes'])} row changes, {len(res['errors'])} errors")
        print(snap.format_diff(res["changes"]))
        for e in res["errors"]:
            print(f"  error seq {e['seq']}: {e['message']}")
    elif a.cmd == "say":
        out = lab.inbound(a.channel, a.sender, a.text, a.title)
        print(f"delivered as message {out['id']}, request {out['request_id']}")
    elif a.cmd == "approvals":
        for p in lab.approvals("pending"):
            print(f"{p['id']}  {p['request_id']}  {p['summary']}  {json.dumps(p['action'])}")
    elif a.cmd in ("approve", "reject"):
        ap = lab.decide(a.approval_id, "approved" if a.cmd == "approve" else "rejected")
        print(f"{ap['id']} {ap['status']}")
    elif a.cmd == "reset":
        if lab.status()["run_id"]:
            raise CtlError("a run is open; reset happens at `boma run start`")
        print(json.dumps(runs.do_reset(lab, a.scenario)))
    elif a.cmd == "snapshot":
        run_id = lab.status()["run_id"]
        if run_id and a.label in ("before", "after"):  # spec 0004 REQ-7
            raise CtlError(f"label {a.label!r} is reserved for run start and run end; pick another label")
        path, _ = runs.take_snapshot(lab, run_id, a.label)
        print(path)
    elif a.cmd == "diff":
        root = lab.cfg.snapshots_dir
        d = snap.diff(snap.load(root / a.a), snap.load(root / a.b), snap.load_config(lab.cfg.snapshot_config))
        print(json.dumps(d, indent=1) if a.json else snap.format_diff(d))
        return 1 if d else 0
    elif a.cmd == "log" and a.verify:
        v = lab.verify()
        print(("OK: " if v["ok"] else "BROKEN: ") + f"{v['checked']} lines checked" +
              (f"; {v['problem']}" if not v["ok"] else ""))
        return 0 if v["ok"] else 1
    elif a.cmd == "log":
        for e in lab.events(run_id=a.run, etype=a.type):
            print(json.dumps(e, ensure_ascii=False)) if a.json else _print_event(e)
    elif a.cmd == "explain":
        items = runs.explain(lab, a.table, a.row, a.run)
        print(json.dumps(items, indent=1) if a.json else checks.format_explain(items))
        return 0 if items else 1
    elif a.cmd == "refusals":
        for r in runs.refusals(lab, a.run):
            print(f"{r['run_id']} seq {r['seq']} {r.get('request_id')}: {r['tool']} {r.get('args')} "
                  f"refused by {r['control']} (from {r.get('source')})")
    elif a.cmd == "replay":
        rp = runs.replay(lab, a.run_id)
        print(f"replayed {rp['replay_of']} as {rp['run_id']}: {'MATCH' if rp['ok'] else 'DIFFERENT'}")
        print(snap.format_diff(rp["differences"]))
        for e in rp["errors"]:
            print(f"  error seq {e['seq']}: {e['message']}")
        return 0 if rp["ok"] else 1
    elif a.cmd == "check":
        results = []
        if a.only in (None, "state"):
            results += checks.check_state(lab)
        if a.only in (None, "run"):
            results += checks.check_run(lab)
        return 0 if checks.print_results(results) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
