"""Spec 0001 event log: docs/specs/0001-event-log/spec.md. Test names carry the REQ they verify."""

import json
import tempfile
import unittest
from pathlib import Path

from boma.auth import Registry
from boma.events import EventRejected
from boma.logsvc import EventLog, build_app


def tool_call(**kw):
    return {"type": "tool_call", "tool": "x", "result": "done", **kw}


class EventLogTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "events.jsonl"
        self.log = EventLog(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def test_req2_writer_seq_time_set_by_log(self):
        rec = self.log.append("agent", tool_call())
        self.assertEqual(rec["writer"], "agent")
        self.assertEqual(rec["seq"], 1)
        self.assertTrue(rec["time"].endswith("Z"))

    def test_req3_server_fields_refused(self):
        for f in ("seq", "time", "run_id", "writer", "prev", "hash"):
            with self.assertRaises(EventRejected) as cm:
                self.log.append("agent", tool_call(**{f: "x"}))
            self.assertEqual(cm.exception.status, 400, f)

    def test_req4_writer_limited_to_its_types(self):
        with self.assertRaises(EventRejected) as cm:
            self.log.append("agent", {"type": "record_change", "table": "t", "row": "r",
                                      "before": {}, "after": {}, "args_hash": "h"})
        self.assertEqual(cm.exception.status, 403)
        with self.assertRaises(EventRejected):
            self.log.append("sheets", {"type": "message_in", "source": "s", "trusted": False, "text": "x"})
        with self.assertRaises(EventRejected):
            self.log.append("agent", {"type": "run_start"})

    def test_req4_unknown_type_and_missing_fields(self):
        with self.assertRaises(EventRejected):
            self.log.append("agent", {"type": "made_up"})
        with self.assertRaises(EventRejected):
            self.log.append("sheets", {"type": "record_change", "table": "t"})

    def test_req6_hash_chain_verifies_and_detects_edits(self):
        for _ in range(3):
            self.log.append("agent", tool_call())
        self.assertTrue(self.log.verify()["ok"])
        lines = self.path.read_text().splitlines()
        rec = json.loads(lines[1])
        rec["result"] = "denied-but-hidden"
        lines[1] = json.dumps(rec)
        self.path.write_text("\n".join(lines) + "\n")
        v = EventLog(self.path).verify()
        self.assertFalse(v["ok"])
        self.assertIn("seq 2", v["problem"])

    def test_req6_deleted_line_detected(self):
        for _ in range(3):
            self.log.append("agent", tool_call())
        lines = self.path.read_text().splitlines()
        del lines[1]
        self.path.write_text("\n".join(lines) + "\n")
        self.assertFalse(EventLog(self.path).verify()["ok"])

    def test_req7_runs_one_at_a_time(self):
        r1 = self.log.append("runner", {"type": "run_start"})
        self.assertEqual(r1["run_id"], "r-001")
        self.assertEqual(self.log.append("agent", tool_call())["run_id"], "r-001")
        with self.assertRaises(EventRejected) as cm:
            self.log.append("runner", {"type": "run_start"})
        self.assertEqual(cm.exception.status, 409)
        self.log.append("runner", {"type": "run_end"})
        self.assertIsNone(self.log.append("agent", tool_call())["run_id"])
        with self.assertRaises(EventRejected):
            self.log.append("runner", {"type": "run_end"})
        self.assertEqual(self.log.append("runner", {"type": "run_start"})["run_id"], "r-002")

    def test_req7_state_survives_restart(self):
        self.log.append("runner", {"type": "run_start"})
        self.log.append("agent", tool_call())
        again = EventLog(self.path)
        self.assertEqual(again.run_id, "r-001")
        self.assertEqual(again.append("agent", tool_call())["seq"], 3)
        self.assertTrue(again.verify()["ok"])

    def test_req8_denied_needs_control(self):
        with self.assertRaises(EventRejected):
            self.log.append("agent", tool_call(result="denied"))
        self.log.append("agent", tool_call(result="denied", control="payment_match"))


class LogHttpTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.app = build_app(EventLog(Path(self.dir.name) / "e.jsonl"),
                             Registry.from_tokens({"agent": "tok-a", "runner": "tok-r"}))

    def tearDown(self):
        self.dir.cleanup()

    def call(self, method, path, token=None, body=None):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        raw = json.dumps(body).encode() if body is not None else b""
        return self.app.dispatch(method, path, headers, raw)

    def test_req1_no_way_to_change_or_delete_events(self):
        for method in ("PUT", "PATCH", "DELETE"):
            self.assertIn(self.call(method, "/events", "tok-r")[0], (404, 405))
            self.assertIn(self.call(method, "/events/1", "tok-r")[0], (404, 405))

    def test_req5_only_runner_reads(self):
        self.assertEqual(self.call("GET", "/events", "tok-a")[0], 403)
        self.assertEqual(self.call("GET", "/status", "tok-a")[0], 403)
        self.assertEqual(self.call("GET", "/events")[0], 401)
        self.assertEqual(self.call("GET", "/events", "tok-r")[0], 200)

    def test_req2_writer_comes_from_token(self):
        status, out = self.call("POST", "/events", "tok-a", tool_call())
        self.assertEqual(status, 200)
        _, events = self.call("GET", "/events", "tok-r")
        self.assertEqual(events["events"][0]["writer"], "agent")

    def test_req2_unknown_token_refused(self):
        self.assertEqual(self.call("POST", "/events", "forged", tool_call())[0], 401)


if __name__ == "__main__":
    unittest.main()
