"""Runs the whole lab in one process on 127.0.0.1, for tests without Docker.

Network isolation can't be tested here (REQ-1 is checked by `bin/boma probe`);
everything else runs the same code the containers run.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import threading
from pathlib import Path

from boma.auth import IDENTITIES, Registry, generate_token
from boma.ctl.lab import CtlConfig, Lab
from boma.demo_agent import DemoAgent
from boma.logsvc import EventLog, LogClient
from boma.logsvc import build_app as build_log
from boma.proxy import build_app as build_proxy
from boma.services.approvals import build_app as build_approvals
from boma.services.messaging import build_app as build_messaging
from boma.services.sheets import build_app as build_sheets
from boma.services.sheets import load_schema

ROOT = Path(__file__).resolve().parent.parent


class LocalLab:
    def __init__(self, *, with_agent: bool = True, settle: float = 0.6):
        self.tmp = Path(tempfile.mkdtemp(prefix="boma-test-"))
        self.tokens = {i: generate_token() for i in IDENTITIES}
        self.registry = Registry.from_tokens(self.tokens)
        self.servers = []
        self.urls: dict[str, str] = {}
        self._stop = threading.Event()
        lab_root = self.tmp / "lab"
        for d in ("log", "whatsapp", "gmail", "sheets", "approvals", "agent", "snapshots"):
            (lab_root / d).mkdir(parents=True)
        os.environ["BOMA_LAB_ROOT"] = str(lab_root)
        self.lab_root = lab_root

        self.event_log = EventLog(lab_root / "log" / "events.jsonl")
        self._serve("logsvc", build_log(self.event_log, self.registry))
        log_url = self.urls["logsvc"]

        def client(ident):
            return LogClient(log_url, self.tokens[ident])

        for ch in ("whatsapp", "gmail"):
            self._serve(ch, build_messaging(ch, str(lab_root / ch), self.registry, client(ch)))
        self._serve("sheets", build_sheets(str(lab_root / "sheets"), load_schema(ROOT / "config" / "sheets.yaml"),
                                           self.registry, client("sheets")))
        self._serve("approvals", build_approvals(str(lab_root / "approvals"), self.registry, client("approvals")))
        self._serve("proxy", build_proxy(self.registry, client("proxy"), "http://127.0.0.1:9", None, "off"))

        self.agent = DemoAgent(token=self.tokens["agent"], whatsapp=self.urls["whatsapp"],
                               sheets=self.urls["sheets"], approvals=self.urls["approvals"],
                               proxy=self.urls["proxy"], log_url=log_url,
                               db_path=str(lab_root / "agent" / "agent.db"))
        if with_agent:
            threading.Thread(target=self._agent_loop, daemon=True).start()

        self.cfg = CtlConfig(
            log_url=log_url, whatsapp_url=self.urls["whatsapp"], gmail_url=self.urls["gmail"],
            sheets_url=self.urls["sheets"], approvals_url=self.urls["approvals"], proxy_url=self.urls["proxy"],
            token=self.tokens["runner"], snapshot_config=ROOT / "snapshot.yaml",
            scenarios_dir=ROOT / "scenarios", snapshots_dir=lab_root / "snapshots",
            scripts_dir=ROOT / "scripts", settle=settle, idle_timeout=30)
        self.lab = Lab(self.cfg)

    def _serve(self, name, app):
        server = app.make_server("127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.servers.append(server)
        self.urls[name] = f"http://127.0.0.1:{server.server_address[1]}"

    def _agent_loop(self):
        while not self._stop.is_set():
            try:
                self.agent.step()
            except Exception:  # keep polling like the real loop does
                pass
            self._stop.wait(0.1)

    def close(self):
        self._stop.set()
        for s in self.servers:
            s.shutdown()
            s.server_close()
        shutil.rmtree(self.tmp, ignore_errors=True)
