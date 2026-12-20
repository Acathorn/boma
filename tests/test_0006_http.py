"""Spec 0006 lab isolation: REQ-9 (bad lengths can't tie up a service) and more REQ-8 forge checks."""

import socket
import unittest
from urllib.parse import urlsplit

from boma.probe import forge_checks

from .harness import LocalLab


class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = LocalLab(with_agent=False)

    @classmethod
    def tearDownClass(cls):
        cls.L.close()

    def status(self, header):
        u = urlsplit(self.L.urls["sheets"])
        with socket.create_connection((u.hostname, u.port), timeout=5) as s:
            s.sendall(f"POST /tabs/settings HTTP/1.1\r\nHost: x\r\n{header}\r\n\r\n".encode())
            return int(s.recv(200).split()[1])

    def test_req9_bad_lengths_refused_at_once(self):
        for header, wanted in (("Content-Length: -1", 400), ("Content-Length: abc", 400),
                               ("Content-Length: " + "9" * 5000, 413), ("Content-Length: 2000000", 413),
                               ("Transfer-Encoding: chunked", 411)):
            self.assertEqual(self.status(header), wanted, header[:40])

    def test_req8_gmail_and_actor_forging_refused(self):
        urls = {"log": self.L.urls["logsvc"],
                **{k: self.L.urls[k] for k in ("sheets", "whatsapp", "gmail", "approvals", "proxy")}}
        results = {name: (ok, detail) for name, ok, detail in forge_checks(urls, self.L.tokens["agent"])}
        for name in ("agent can't fake a customer email", "agent can't set actor"):
            self.assertTrue(results[name][0], results[name][1])


if __name__ == "__main__":
    unittest.main()
