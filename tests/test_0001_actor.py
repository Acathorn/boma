"""Spec 0001 event log, REQ-9: the agent can't name another program as `actor`."""

import tempfile
import unittest
from pathlib import Path

from boma.events import EventRejected
from boma.logsvc import EventLog


class ActorTest(unittest.TestCase):
    def test_req9_agent_cannot_claim_another_actor(self):
        with tempfile.TemporaryDirectory() as d:
            log = EventLog(Path(d) / "e.jsonl")
            event = {"type": "tool_call", "tool": "x", "result": "done"}
            for actor in ("runner", "sheets", None, ["agent"]):
                with self.assertRaises(EventRejected) as cm:
                    log.append("agent", {**event, "actor": actor})
                self.assertEqual(cm.exception.status, 400)
            log.append("agent", {**event, "actor": "agent"})
            log.append("sheets", {"type": "record_change", "table": "t", "row": "r", "before": {}, "after": {},
                                  "args_hash": "h", "actor": "agent"})
            self.assertEqual(log.seq, 2)


if __name__ == "__main__":
    unittest.main()
