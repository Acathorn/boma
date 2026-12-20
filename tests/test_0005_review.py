"""Spec 0005 runs and replay: cases found in the 2026-12-20 review."""

import threading
import time
import unittest
from unittest import mock

from boma.ctl import checks, runs
from boma.ctl.lab import CtlError
from boma.web import call

from .harness import LocalLab

ACTION = {"service": "sheets", "op": "update", "tab": "invoices", "key": "INV-001", "set": {"status": "paid"}}


class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.L = LocalLab(with_agent=False, settle=0.3)
        self.lab = self.L.lab

    def tearDown(self):
        self.L.close()

    def x(self, method, svc, path, body):
        return call(method, self.L.urls[svc] + path, token=self.L.tokens["agent"], body=body)[1]

    def test_req2_waits_for_an_open_model_call(self):
        log = self.L.event_log
        call_ev = {"type": "model_call", "body_hash": "h", "request_id": "q"}
        log.append("runner", {"type": "run_start"})
        log.append("proxy", call_ev)

        def reply():
            time.sleep(1.2)
            log.append("proxy", {**call_ev, "type": "model_reply", "reply": {}})

        t = threading.Thread(target=reply)
        t.start()
        self.lab.wait_idle()
        self.assertEqual(self.lab.events()[-1]["type"], "model_reply")
        t.join()

    def test_req2_old_unanswered_call_does_not_block(self):
        self.L.event_log.append("proxy", {"type": "model_call", "body_hash": "h", "request_id": "q"})
        self.assertTrue(self.lab.model_call_open())
        with mock.patch("boma.ctl.lab.MODEL_CALL_MAX", 0):
            self.assertFalse(self.lab.model_call_open())

    def test_req3_late_approval_did_not_allow_the_change(self):
        runs.do_reset(self.lab, "default")
        ap = self.x("POST", "approvals", "/approvals", {"action": ACTION})
        self.x("PATCH", "sheets", "/tabs/invoices/INV-001", {"set": ACTION["set"], "approval_id": ap["id"]})
        self.lab.decide(ap["id"], "approved")
        items = runs.explain(self.lab, "invoices", "INV-001")
        self.assertIsNone(items[0]["approval"]["decision"])
        self.assertIn("NOT DECIDED before the change", checks.format_explain(items))

    def test_req5_failed_replay_closes_its_run(self):
        run_id = runs.run_start(self.lab, "default", "off")
        self.lab.inbound("whatsapp", "+254700000001", "hi")
        runs.run_end(self.lab)
        with mock.patch.object(self.lab, "inbound", side_effect=CtlError("boom")), self.assertRaises(CtlError):
            runs.replay(self.lab, run_id)
        self.assertIsNone(self.lab.status()["run_id"])
        self.assertEqual(self.lab.events()[-1]["status"], "aborted")

    def test_req4_demo_agent_survives_odd_model_output(self):
        runs.run_start(self.lab, "default", "off")
        for invoice in ("INV 1", "INV-001?x=1", "../customers/C-001"):
            with mock.patch.object(self.L.agent, "_ask_model",
                                   return_value={"intent": "claim_payment", "invoice": invoice, "code": "a b"}):
                self.lab.inbound("whatsapp", "+254700000001", "hi")
                self.L.agent.step()
            self.assertEqual(self.lab.events(etype="tool_call")[-1]["control"], "invoice_exists", invoice)


if __name__ == "__main__":
    unittest.main()
