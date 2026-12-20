"""Spec 0004 snapshot and reset: docs/specs/0004-snapshot-reset/spec.md. Test names carry the REQ they verify."""

import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from boma.ctl import checks, runs
from boma.ctl import snapshot as snap
from boma.ctl.lab import CtlError

from .harness import ROOT, LocalLab


class SnapshotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = LocalLab(with_agent=False, settle=0.3)
        cls.lab = cls.L.lab
        cls.specs = snap.load_config(ROOT / "snapshot.yaml")

    @classmethod
    def tearDownClass(cls):
        cls.L.close()

    def setUp(self):
        runs.do_reset(self.lab, "default", log_it=False)

    def test_req1_snapshot_covers_every_listed_table(self):
        path, doc = runs.take_snapshot(self.lab, None, f"t1-{id(self)}")
        for spec in self.specs:
            self.assertEqual(set(doc["files"][spec.name]), set(spec.tables))
        self.assertEqual(len(doc["files"]["sheets"]["customers"]["rows"]), 10)
        ev = self.lab.events(etype="state_snapshot")[-1]
        self.assertEqual(ev["snapshot_hash"], snap.doc_hash(path))

    def test_req2_missing_file_is_an_error(self):
        bad = [snap.FileSpec("ghost", Path(self.L.tmp) / "nope.db", ["t"])]
        with self.assertRaises(CtlError):
            snap.take(bad)
        self.assertFalse((Path(self.L.tmp) / "nope.db").exists(), "snapshot must not create the file")

    def test_req2_missing_table_is_an_error(self):
        spec = self.specs[0]
        with self.assertRaises(CtlError):
            snap.take([snap.FileSpec(spec.name, spec.path, ["no_such_table"])])

    def test_req3_diff_added_removed_changed_and_ignore(self):
        a = {"files": {"f": {"t": {"key": ["id"], "rows": [{"id": 1, "v": "x", "ts": "1"}, {"id": 2, "v": "y", "ts": "1"}]}}}}
        b = {"files": {"f": {"t": {"key": ["id"], "rows": [{"id": 1, "v": "x", "ts": "2"}, {"id": 3, "v": "z", "ts": "1"}]}}}}
        d = snap.diff(a, b, [snap.FileSpec("f", Path("x"), ["t"], ignore=["ts"])])
        self.assertEqual([(c["key"], c["kind"]) for c in d], [("2", "removed"), ("3", "added")])
        d = snap.diff(a, b, [snap.FileSpec("f", Path("x"), ["t"])])
        self.assertIn(("1", "changed"), [(c["key"], c["kind"]) for c in d])

    def test_req4_reset_restores_scenario(self):
        conn = sqlite3.connect(self.specs[0].path, isolation_level=None)
        conn.execute("DELETE FROM customers")
        conn.close()
        loaded = runs.do_reset(self.lab, "default", log_it=False)
        self.assertEqual(loaded["sheets.customers"], 10)

    def test_req4_bad_csv_aborts_and_rolls_back(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(ROOT / "scenarios" / "default", tmp / "broken")
            (tmp / "broken" / "sheets" / "invoices.csv").write_text("id,nonsense\nINV-1,x\n")
            with self.assertRaises(CtlError):
                snap.reset(self.specs, tmp / "broken")
            conn = sqlite3.connect(self.specs[0].path)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0], 10)
            conn.close()
        finally:
            shutil.rmtree(tmp)

    def test_req6_unknown_scenario_file_is_an_error(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(ROOT / "scenarios" / "default", tmp / "typo")
            (tmp / "typo" / "sheets" / "invoces.csv").write_text("id\n")
            with self.assertRaises(CtlError):
                snap.reset(self.specs, tmp / "typo")
            with self.assertRaises(CtlError):
                snap.reset(self.specs, tmp / "does-not-exist")
        finally:
            shutil.rmtree(tmp)

    def test_req5_hand_edit_detected_and_reset_restores(self):
        results = checks.check_state(self.lab)
        for name, ok, detail in results:
            self.assertTrue(ok, f"{name}: {detail}")


if __name__ == "__main__":
    unittest.main()
