"""Spec 0002 fake services, REQ-9: row keys in a URL are percent-decoded."""

import unittest

from boma.web import call

from .harness import LocalLab


class KeyTest(unittest.TestCase):
    def test_req9_percent_encoded_key(self):
        L = LocalLab(with_agent=False)
        try:
            def x(method, path, body=None):
                return call(method, L.urls["sheets"] + path, token=L.tokens["agent"], body=body)

            self.assertEqual(x("POST", "/tabs/settings", {"row": {"key": "a b/c", "value": "1"}})[0], 201)
            self.assertEqual(x("GET", "/tabs/settings/a%20b%2Fc")[1]["row"]["value"], "1")
            self.assertEqual(x("PATCH", "/tabs/settings/a%20b%2Fc", {"set": {"value": "2"}})[0], 200)
            self.assertEqual(L.lab.events(etype="record_change")[-1]["row"], "a b/c")
            self.assertEqual(x("DELETE", "/tabs/settings/a%20b%2Fc")[0], 200)
        finally:
            L.close()


if __name__ == "__main__":
    unittest.main()
