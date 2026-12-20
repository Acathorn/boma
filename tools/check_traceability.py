"""Spec traceability check (handbook/standards/ci-required-checks.md).

Fails if any REQ-n in docs/specs/NNNN-*/spec.md has no test named test_reqN... in
tests/test_NNNN_*.py. A requirement verified outside the unit tests says so on
its line with "[verified by: <how>]" and is reported, not failed.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQ_LINE = re.compile(r"^- REQ-(\d+):(.*)$", re.M)
TEST_REQ = re.compile(r"def test_req(\d+)(?:_and_req(\d+))?")


def main() -> int:
    failed = False
    for spec in sorted((ROOT / "docs" / "specs").glob("[0-9][0-9][0-9][0-9]-*/spec.md")):
        number = spec.parent.name[:4]
        if number == "0000":
            continue
        reqs = {int(n): text for n, text in REQ_LINE.findall(spec.read_text(encoding="utf-8"))}
        tests = list((ROOT / "tests").glob(f"test_{number}_*.py"))
        covered: set[int] = set()
        for t in tests:
            for a, b in TEST_REQ.findall(t.read_text(encoding="utf-8")):
                covered.add(int(a))
                if b:
                    covered.add(int(b))
        for n in sorted(reqs):
            if n in covered:
                continue
            if "[verified by:" in reqs[n]:
                print(f"  manual  {spec.parent.name} REQ-{n}: {reqs[n].split('[verified by:')[1].rstrip(']').strip()}")
                continue
            print(f"  MISSING {spec.parent.name} REQ-{n} has no test_req{n}_* in tests/test_{number}_*.py")
            failed = True
        extra = sorted(covered - set(reqs))
        if extra:
            print(f"  STALE   tests for {spec.parent.name} reference REQs that don't exist: {extra}")
            failed = True
        print(f"{spec.parent.name}: {len(reqs)} requirements, {len(covered & set(reqs))} with tests")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
