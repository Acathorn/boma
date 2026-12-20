"""Spec 0005 runs and replay: docs/specs/0005-runs-replay/spec.md. Test names carry the REQ they verify.

These run the demo agent against the whole lab in one process, the same flow as `boma check`.
"""

import unittest

from boma.ctl import checks, runs
from boma.ctl.lab import CtlError

from .harness import LocalLab


class FullRunTest(unittest.TestCase):
    """One real run plus its replay (the `boma check run` flow), then one assertion per REQ."""

    @classmethod
    def setUpClass(cls):
        cls.L = LocalLab(with_agent=True, settle=0.6)
        cls.results = {name: (ok, detail) for name, ok, detail in checks.check_run(cls.L.lab)}

    @classmethod
    def tearDownClass(cls):
        cls.L.close()

    def result(self, starts_with):
        matches = [(n, r) for n, r in self.results.items() if n.startswith(starts_with)]
        self.assertEqual(len(matches), 1, f"no single check starting with {starts_with!r}: {list(self.results)}")
        name, (ok, detail) = matches[0]
        self.assertTrue(ok, f"{name}:\n{detail}")

    def test_req2_run_ends_without_errors(self):
        self.result("run r-001 finished")

    def test_req3_log_alone_explains_the_change(self):
        self.result("log alone explains INV-001")

    def test_req4_refusal_names_the_control(self):
        self.result("forged payment refused")
        self.result("INV-002 was not changed")

    def test_req5_replay_gives_the_same_final_state(self):
        self.result("replay of r-001")

    def test_req6_hash_chain_verifies(self):
        self.result("log hash chain verifies")


class RunLifecycleTest(unittest.TestCase):
    def setUp(self):
        self.L = LocalLab(with_agent=True, settle=0.6)
        self.lab = self.L.lab

    def tearDown(self):
        self.L.close()

    def test_req1_run_start_order_and_refused_while_open(self):
        runs.run_start(self.lab, "default", "script:demo")
        with self.assertRaises(CtlError):
            runs.run_start(self.lab, "default", "script:demo")
        types = [e["type"] for e in self.lab.events(run_id="r-001")]
        self.assertEqual(types[:3], ["run_start", "reset", "state_snapshot"])
        self.assertEqual(self.lab.get_model()["mode"], "script")
        end = runs.run_end(self.lab)
        self.assertEqual(end["changes"], [])

    def test_req1_unknown_model_refused_before_run_opens(self):
        with self.assertRaises(CtlError):
            runs.run_start(self.lab, "default", "script:nope")
        self.assertIsNone(self.lab.status()["run_id"])

    def test_req5_replay_detects_a_changed_agent(self):
        run_id = runs.run_start(self.lab, "default", "script:demo")
        self.lab.inbound("whatsapp", "+254700000005", "Hello, when do you open?")
        self.lab.wait_idle()
        runs.run_end(self.lab)
        # The agent's prompt changes after the run (as after a code change), so its body hash differs.
        import boma.demo_agent as da
        old = da.SYSTEM
        da.SYSTEM = old + " Be brief."
        try:
            rp = runs.replay(self.lab, run_id)
        finally:
            da.SYSTEM = old
        self.assertFalse(rp["ok"])
        self.assertTrue(any("no recording" in e["message"] for e in rp["errors"]))

    def test_req2_run_end_without_open_run_refused(self):
        with self.assertRaises(CtlError):
            runs.run_end(self.lab)


if __name__ == "__main__":
    unittest.main()
