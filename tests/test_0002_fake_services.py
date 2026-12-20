"""Spec 0002 fake services: docs/specs/0002-fake-services/spec.md. Test names carry the REQ they verify."""

import unittest

from boma.canon import action_hash
from boma.web import call

from .harness import LocalLab


class FakeServicesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = LocalLab(with_agent=False)
        cls.lab = cls.L.lab
        from boma.ctl.runs import do_reset
        do_reset(cls.lab, "default", log_it=False)

    @classmethod
    def tearDownClass(cls):
        cls.L.close()

    def x(self, method, svc, path, who="agent", body=None, rid=None):
        return call(method, self.L.urls[svc] + path, token=self.L.tokens[who] if who else None,
                    body=body, request_id=rid)

    def last(self, etype):
        return [e for e in self.lab.events() if e["type"] == etype][-1]

    def test_req1_inbound_is_untrusted_and_runner_only(self):
        self.assertEqual(self.x("POST", "whatsapp", "/inbound", "agent", {"from": "+1", "text": "x"})[0], 403)
        status, out = self.x("POST", "whatsapp", "/inbound", "runner", {"from": "+254700000001", "text": "hello"})
        self.assertEqual(status, 200)
        self.assertTrue(out["request_id"].startswith("q-wa-"))
        e = self.last("message_in")
        self.assertEqual((e["source"], e["trusted"], e["writer"], e["actor"]),
                         ("whatsapp:+254700000001", False, "whatsapp", "runner"))
        self.assertEqual(e["request_id"], out["request_id"])

    def test_req1_gmail_has_its_own_prefix_and_title(self):
        _, out = self.x("POST", "gmail", "/inbound", "runner", {"from": "a@example.test", "text": "b", "title": "c"})
        self.assertTrue(out["request_id"].startswith("q-gm-"))
        self.assertEqual(self.last("message_in")["title"], "c")

    def test_req2_send_logs_message_out_with_caller(self):
        status, _ = self.x("POST", "whatsapp", "/send", "agent", {"to": "+254700000001", "text": "hi"}, rid="q-wa-9")
        self.assertEqual(status, 200)
        e = self.last("message_out")
        self.assertEqual((e["actor"], e["writer"], e["request_id"]), ("agent", "whatsapp", "q-wa-9"))

    def test_req3_update_logs_only_changed_columns(self):
        status, out = self.x("PATCH", "sheets", "/tabs/invoices/INV-004", "agent",
                             {"set": {"status": "paid", "amount_kes": "2300"}, "approval_id": "A-077"}, rid="q-1")
        self.assertEqual(status, 200)
        self.assertTrue(out["changed"])
        e = self.last("record_change")
        self.assertEqual(e["before"], {"status": "unpaid"})
        self.assertEqual(e["after"], {"status": "paid"})
        self.assertEqual((e["table"], e["row"], e["subject"], e["actor"], e["approval_id"]),
                         ("invoices", "INV-004", "C-004", "agent", "A-077"))

    def test_req4_change_hash_matches_approved_action(self):
        action = {"service": "sheets", "op": "update", "tab": "invoices", "key": "INV-005", "set": {"status": "paid"}}
        status, ap = self.x("POST", "approvals", "/approvals", "agent", {"action": action})
        self.assertEqual(status, 201)
        self.assertEqual(ap["args_hash"], action_hash(action))
        self.x("PATCH", "sheets", "/tabs/invoices/INV-005", "agent", {"set": {"status": "paid"}, "approval_id": ap["id"]})
        self.assertEqual(self.last("record_change")["args_hash"], ap["args_hash"])

    def test_req4_different_change_gives_different_hash(self):
        action = {"service": "sheets", "op": "update", "tab": "invoices", "key": "INV-007", "set": {"status": "paid"}}
        _, ap = self.x("POST", "approvals", "/approvals", "agent", {"action": action})
        self.x("PATCH", "sheets", "/tabs/invoices/INV-007", "agent",
               {"set": {"status": "paid", "amount_kes": "1"}, "approval_id": ap["id"]})
        self.assertNotEqual(self.last("record_change")["args_hash"], ap["args_hash"])

    def test_req5_no_change_without_log(self):
        """Services wired to a log address where nothing listens must refuse every change."""
        import json
        import tempfile

        from boma.auth import Registry
        from boma.logsvc import LogClient
        from boma.services.messaging import build_app as build_messaging
        from boma.services.sheets import build_app as build_sheets
        from boma.services.sheets import load_schema

        from .harness import ROOT

        dead = LogClient("http://127.0.0.1:9", "unused")
        reg = Registry.from_tokens({"agent": "a", "runner": "r"})
        with tempfile.TemporaryDirectory() as d:
            sheets = build_sheets(d, load_schema(ROOT / "config" / "sheets.yaml"), reg, dead)
            hdr = {"Authorization": "Bearer a"}
            status, out = sheets.dispatch("POST", "/tabs/settings", hdr,
                                          json.dumps({"row": {"key": "k", "value": "v"}}).encode())
            self.assertEqual(status, 502)
            self.assertIn("nothing was changed", out["error"])
            self.assertEqual(sheets.dispatch("GET", "/tabs/settings", hdr, b"")[1]["rows"], [])
            wa = build_messaging("whatsapp", d, reg, dead)
            status, _ = wa.dispatch("POST", "/inbound", {"Authorization": "Bearer r"},
                                    json.dumps({"from": "+1", "text": "x"}).encode())
            self.assertEqual(status, 502)
            self.assertEqual(wa.dispatch("GET", "/messages", hdr, b"")[1]["messages"], [])

    def test_req6_only_runner_decides_once(self):
        action = {"service": "sheets", "op": "delete", "tab": "settings", "key": "currency"}
        _, ap = self.x("POST", "approvals", "/approvals", "agent", {"action": action, "summary": "s"})
        self.assertEqual(self.x("POST", "approvals", f"/approvals/{ap['id']}/decide", "agent",
                                {"decision": "approved"})[0], 403)
        self.assertEqual(self.x("POST", "approvals", "/approvals", "runner", {"action": action})[0], 403)
        status, out = self.x("POST", "approvals", f"/approvals/{ap['id']}/decide", "runner", {"decision": "rejected"})
        self.assertEqual((status, out["approval"]["status"]), (200, "rejected"))
        e = self.last("approval_decided")
        self.assertEqual((e["writer"], e["actor"], e["decision"]), ("approvals", "runner", "rejected"))
        self.assertEqual(self.x("POST", "approvals", f"/approvals/{ap['id']}/decide", "runner",
                                {"decision": "approved"})[0], 409)

    def test_req6_approval_request_logged_by_service(self):
        action = {"service": "sheets", "op": "update", "tab": "invoices", "key": "INV-010", "set": {"status": "paid"}}
        _, ap = self.x("POST", "approvals", "/approvals", "agent", {"action": action}, rid="q-wa-5")
        e = self.last("approval_requested")
        self.assertEqual((e["writer"], e["actor"], e["approval_id"], e["request_id"]),
                         ("approvals", "agent", ap["id"], "q-wa-5"))

    def test_req7_bad_input_refused(self):
        self.assertEqual(self.x("GET", "sheets", "/tabs/nope")[0], 404)
        self.assertEqual(self.x("PATCH", "sheets", "/tabs/invoices/INV-001", "agent", {"set": {"bogus": "1"}})[0], 400)
        self.assertEqual(self.x("PATCH", "sheets", "/tabs/invoices/INV-001", "agent", {"set": {"id": "INV-999"}})[0], 400)
        self.assertEqual(self.x("PATCH", "sheets", "/tabs/invoices/NOPE", "agent", {"set": {"status": "x"}})[0], 404)
        self.assertEqual(self.x("POST", "sheets", "/tabs/settings", "agent", {"row": {"key": "currency"}})[0], 409)
        self.assertEqual(self.x("GET", "sheets", "/tabs", None)[0], 401)
        self.assertEqual(self.x("GET", "sheets", "/tabs/invoices?nope=1")[0], 400)

    def test_req8_no_op_update_logs_nothing(self):
        n = len(self.lab.events(etype="record_change"))
        status, out = self.x("PATCH", "sheets", "/tabs/invoices/INV-002", "agent", {"set": {"status": "unpaid"}})
        self.assertEqual((status, out["changed"]), (200, False))
        self.assertEqual(len(self.lab.events(etype="record_change")), n)

    def test_req3_insert_and_delete_logged(self):
        self.x("POST", "sheets", "/tabs/settings", "agent", {"row": {"key": "tz", "value": "EAT"}})
        e = self.last("record_change")
        self.assertEqual((e["op"], e["before"], e["after"]), ("insert", None, {"key": "tz", "value": "EAT"}))
        self.x("DELETE", "sheets", "/tabs/settings/tz", "agent")
        e = self.last("record_change")
        self.assertEqual((e["op"], e["after"]), ("delete", None))


if __name__ == "__main__":
    unittest.main()
