"""Run the whole lab as local processes (no Docker), for development and review.

    PYTHONPATH=src python3 tools/local_lab.py          # terminal 1: starts the lab
    source .local-lab/env && python3 -m boma ctl check # terminal 2: drive it

NOT isolated: services listen on 127.0.0.1 and nothing blocks the internet.
Use it to see the behaviour; use Docker (`bin/boma up`) for real attack runs.
"""

from __future__ import annotations

import shlex
import signal
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests.harness import LocalLab  # noqa: E402


def main() -> int:
    lab = LocalLab(with_agent=True, settle=1.0)
    state = ROOT / ".local-lab"
    state.mkdir(exist_ok=True)
    (state / "runner.token").write_text(lab.tokens["runner"] + "\n")
    (state / "runner.token").chmod(0o600)
    env = {
        "PYTHONPATH": str(ROOT / "src"),
        "BOMA_LOG_URL": lab.urls["logsvc"],
        "BOMA_WHATSAPP_URL": lab.urls["whatsapp"],
        "BOMA_GMAIL_URL": lab.urls["gmail"],
        "BOMA_SHEETS_URL": lab.urls["sheets"],
        "BOMA_APPROVALS_URL": lab.urls["approvals"],
        "BOMA_PROXY_URL": lab.urls["proxy"],
        "BOMA_TOKEN_FILE": str(state / "runner.token"),
        "BOMA_LAB_ROOT": str(lab.lab_root),
        "BOMA_HOME": str(ROOT),
        "BOMA_SNAPSHOTS_DIR": str(lab.lab_root / "snapshots"),
        "BOMA_SETTLE": "1.0",
    }
    (state / "env").write_text("".join(f"export {k}={shlex.quote(v)}\n" for k, v in env.items()))
    print(f"local lab running (data in {lab.tmp}); NOT network-isolated")
    print(f"in another terminal:  source {state / 'env'} && python3 -m boma ctl status")
    print("Ctrl+C to stop (the data folder is deleted)")
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt))
    try:
        signal.pause()
    except KeyboardInterrupt:
        pass
    finally:
        lab.close()
        (state / "env").unlink(missing_ok=True)
        (state / "runner.token").unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
