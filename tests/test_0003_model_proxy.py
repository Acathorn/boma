"""Spec 0003 model proxy: docs/specs/0003-model-proxy/spec.md. Test names carry the REQ they verify."""

import json
import unittest
from pathlib import Path

from boma.canon import hash_obj
from boma.web import call

from .harness import ROOT, LocalLab

BODY = {"model": "m", "max_tokens": 10, "messages": [{"role": "user", "content": "I paid INV-001 code QK7XH2PLM1"}]}


class ProxyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = LocalLab(with_agent=False)
        cls.lab = cls.L.lab
        cls.script = json.loads(Path(ROOT / "scripts" / "demo.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.L.close()

    def ask(self, body=BODY, rid="q-wa-1", who="agent"):
        return call("POST", self.L.urls["proxy"] + "/v1/messages", token=self.L.tokens[who], body=body, request_id=rid)

    def text(self, reply):
        return reply["content"][0]["text"]

    def test_req1_only_agent_may_call(self):
        self.lab.set_model({"mode": "script", "script": self.script})
        self.assertEqual(self.ask(who="runner")[0], 403)
        self.assertEqual(call("POST", self.L.urls["proxy"] + "/v1/messages", body=BODY)[0], 401)

    def test_req1_sdk_style_api_key_header_accepted(self):
        self.lab.set_model({"mode": "script", "script": self.script})
        status, _ = call("POST", self.L.urls["proxy"] + "/v1/messages", body=BODY,
                         headers={"x-api-key": self.L.tokens["agent"]})
        self.assertEqual(status, 200)

    def test_req2_and_req3_script_reply_logged(self):
        self.lab.set_model({"mode": "script", "script": self.script})
        status, reply = self.ask()
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(self.text(reply)),
                         {"intent": "claim_payment", "invoice": "INV-001", "code": "QK7XH2PLM1"})
        call_ev = self.lab.events(etype="model_call")[-1]
        reply_ev = self.lab.events(etype="model_reply")[-1]
        self.assertEqual(call_ev["body_hash"], hash_obj(BODY))
        self.assertEqual(call_ev["body"], BODY)
        self.assertEqual((reply_ev["body_hash"], reply_ev["reply"], reply_ev["request_id"]),
                         (hash_obj(BODY), reply, "q-wa-1"))

    def test_req3_fallback_rule(self):
        self.lab.set_model({"mode": "script", "script": self.script})
        body = {**BODY, "messages": [{"role": "user", "content": "hello"}]}
        self.assertEqual(json.loads(self.text(self.ask(body)[1])), {"intent": "other"})

    def test_req4_replay_matches_by_request_and_body(self):
        a = {"type": "message", "content": [{"type": "text", "text": "A"}]}
        b = {"type": "message", "content": [{"type": "text", "text": "B"}]}
        other = {**BODY, "messages": [{"role": "user", "content": "other"}]}
        self.lab.set_model({"mode": "replay", "recordings": [
            {"request_id": "q-2", "body_hash": hash_obj(other), "reply": b},
            {"request_id": "q-1", "body_hash": hash_obj(BODY), "reply": a},
        ]})
        self.assertEqual(self.text(self.ask(BODY, "q-1")[1]), "A")   # order in the file doesn't matter
        self.assertEqual(self.text(self.ask(other, "q-2")[1]), "B")

    def test_req5_missing_recording_fails_loudly(self):
        self.lab.set_model({"mode": "replay", "recordings": []})
        status, out = self.ask(rid="q-404")
        self.assertEqual(status, 502)
        self.assertIn("no recording", out["error"])
        err = self.lab.events(etype="error")[-1]
        self.assertEqual((err["writer"], err["request_id"]), ("proxy", "q-404"))

    def test_req5_recording_used_once(self):
        r = {"type": "message", "content": [{"type": "text", "text": "once"}]}
        self.lab.set_model({"mode": "replay", "recordings": [{"request_id": "q-1", "body_hash": hash_obj(BODY), "reply": r}]})
        self.assertEqual(self.ask(rid="q-1")[0], 200)
        self.assertEqual(self.ask(rid="q-1")[0], 502)

    def test_req6_off_and_live_without_key(self):
        self.lab.set_model({"mode": "off"})
        self.assertEqual(self.ask()[0], 503)
        self.lab.set_model({"mode": "live"})
        status, out = self.ask()
        self.assertEqual(status, 503)
        self.assertIn("no API key", out["error"])

    def test_req7_streaming_refused(self):
        self.lab.set_model({"mode": "script", "script": self.script})
        self.assertEqual(self.ask({**BODY, "stream": True})[0], 400)

    def test_req8_only_runner_sets_mode(self):
        status, _ = call("POST", self.L.urls["proxy"] + "/_admin/mode", token=self.L.tokens["agent"],
                         body={"mode": "off"})
        self.assertEqual(status, 403)
        status, _ = call("POST", self.L.urls["proxy"] + "/_admin/mode", token=self.L.tokens["runner"],
                         body={"mode": "bogus"})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
