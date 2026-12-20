"""Spec 0003 model proxy, REQ-9: every logged model_call is closed by a model_reply or an error."""

import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from tempfile import TemporaryDirectory

from boma.auth import Registry
from boma.proxy import build_app
from boma.web import ApiError


class FakeLog:
    def __init__(self, refuse=()):
        self.events, self.refuse = [], refuse

    def emit(self, event):
        if event["type"] in self.refuse:
            raise ApiError(413, {"error": "event too large"}, "POST", "log")
        self.events.append(event)
        return {}


class NotJson(BaseHTTPRequestHandler):
    def do_POST(self):
        self.send_response(200)
        self.send_header("Content-Length", "4")
        self.end_headers()
        self.wfile.write(b"oops")

    def log_message(self, *args):
        pass


def ask(app, body):
    return app.dispatch("POST", "/v1/messages", {"Authorization": "Bearer a"}, body)


class EveryCallAnsweredTest(unittest.TestCase):
    def app(self, log, mode, upstream="http://127.0.0.1:9", key_file=None):
        app = build_app(Registry.from_tokens({"agent": "a", "runner": "r"}), log, upstream, key_file)
        status, _ = app.dispatch("POST", "/_admin/mode", {"Authorization": "Bearer r"}, mode)
        self.assertEqual(status, 200)
        return app

    def test_req9_malformed_messages(self):
        log = FakeLog()
        app = self.app(log, b'{"mode": "script", "script": {"rules": [{"text": "x"}]}}')
        self.assertEqual(ask(app, b'{"messages": ["not an object"]}')[0], 502)
        self.assertEqual([e["type"] for e in log.events], ["model_call", "error"])

    def test_req9_reply_too_large_to_log(self):
        log = FakeLog(refuse=("model_reply",))
        app = self.app(log, b'{"mode": "script", "script": {"rules": [{"text": "x"}]}}')
        self.assertEqual(ask(app, b'{"messages": []}')[0], 502)
        self.assertEqual([e["type"] for e in log.events], ["model_call", "error"])

    def test_req9_upstream_sends_bad_json(self):
        server = HTTPServer(("127.0.0.1", 0), NotJson)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with TemporaryDirectory() as d:
                with open(f"{d}/key", "w") as f:
                    f.write("fake")
                log = FakeLog()
                app = self.app(log, b'{"mode": "live"}', f"http://127.0.0.1:{server.server_address[1]}", f"{d}/key")
                self.assertEqual(ask(app, b'{"messages": []}')[0], 502)
                self.assertEqual([e["type"] for e in log.events], ["model_call", "error"])
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
