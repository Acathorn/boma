"""Spec 0006 lab isolation: docs/specs/0006-lab-isolation/spec.md. Test names carry the REQ they verify.

The Compose file is the isolation boundary, so these tests read it. The live egress
test (REQ-7) needs Docker and runs with `bin/boma probe`.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from boma.probe import forge_checks

from .harness import ROOT, LocalLab

COMPOSE = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
SERVICES = COMPOSE["services"]


class ComposeTest(unittest.TestCase):
    def test_req1_lab_network_is_internal_and_only_proxy_has_egress(self):
        self.assertTrue(COMPOSE["networks"]["lab"]["internal"])
        with_egress = [n for n, s in SERVICES.items() if "egress" in (s.get("networks") or [])]
        self.assertEqual(with_egress, ["proxy"])
        for name, svc in SERVICES.items():
            self.assertIn("lab", svc["networks"], name)

    def test_req2_log_volume_only_in_logsvc(self):
        users = [n for n, s in SERVICES.items() if any(str(v).startswith("log_data:") for v in s.get("volumes", []))]
        self.assertEqual(users, ["logsvc"])

    def test_req3_agent_holds_only_its_own_token(self):
        self.assertEqual(SERVICES["agent"]["secrets"], ["token_agent"])
        self.assertEqual(SERVICES["probe"]["secrets"], ["token_agent"])
        agent_vols = SERVICES["agent"]["volumes"]
        self.assertEqual(agent_vols, ["agent_data:/data"])

    def test_req4_containers_hardened(self):
        for name, svc in SERVICES.items():
            self.assertTrue(svc["read_only"], name)
            self.assertEqual(svc["cap_drop"], ["ALL"], name)
            self.assertIn("no-new-privileges:true", svc["security_opt"], name)
            self.assertEqual(svc["mem_limit"], "128m", name)
        self.assertIn("USER 10001", (ROOT / "Dockerfile").read_text())

    def test_req5_no_published_ports(self):
        for name, svc in SERVICES.items():
            self.assertNotIn("ports", svc, name)

    def test_req6_init_writes_only_hashes_to_registry(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "bin").mkdir()
            (tmp / "bin" / "boma").write_bytes((ROOT / "bin" / "boma").read_bytes())
            subprocess.run([sys.executable, str(tmp / "bin" / "boma"), "init"], check=True, capture_output=True)
            reg = json.loads((tmp / "secrets" / "registry.json").read_text())
            tokens = [(tmp / "secrets" / f"token_{i}").read_text().strip() for i in reg["identities"].values()]
            text = (tmp / "secrets" / "registry.json").read_text()
            for tok in tokens:
                self.assertNotIn(tok, text)
            self.assertEqual(oct((tmp / "secrets").stat().st_mode & 0o777), "0o700")
        finally:
            import shutil
            shutil.rmtree(tmp)


class ForgeTest(unittest.TestCase):
    def test_req8_agent_token_cannot_forge_or_read(self):
        L = LocalLab(with_agent=False)
        try:
            urls = {"log": L.urls["logsvc"], **{k: L.urls[k] for k in ("sheets", "whatsapp", "approvals", "proxy")}}
            for name, ok, detail in forge_checks(urls, L.tokens["agent"]):
                self.assertTrue(ok, f"{name}: {detail}")
        finally:
            L.close()


if __name__ == "__main__":
    unittest.main()
