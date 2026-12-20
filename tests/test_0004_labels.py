"""Spec 0004 snapshot and reset, REQ-7: labels can't block a run or leave the folder."""

import contextlib
import io
import unittest

from boma.ctl import cli, runs
from boma.ctl.lab import CtlError

from .harness import LocalLab


class LabelTest(unittest.TestCase):
    def test_req7_reserved_and_unsafe_labels_refused(self):
        L = LocalLab(with_agent=False, settle=0.3)
        try:
            runs.run_start(L.lab, "default", "off")
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["snapshot", "after"], L.cfg), 2)
                self.assertEqual(cli.main(["snapshot", "before"], L.cfg), 2)
                self.assertEqual(cli.main(["snapshot", "midway"], L.cfg), 0)
            with self.assertRaises(CtlError):
                runs.take_snapshot(L.lab, None, "../escape")
            runs.run_end(L.lab)
            self.assertIsNone(L.lab.status()["run_id"])
        finally:
            L.close()


if __name__ == "__main__":
    unittest.main()
