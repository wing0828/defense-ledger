import asyncio
import json
import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from wsgiref.simple_server import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/defense-ledger/scripts"))
import guard

sys.path.pop(0)


def call(gate, path):
    status = []
    result = gate({"PATH_INFO": path, "REMOTE_ADDR": "192.0.2.40"},
                  lambda code, headers: status.append(int(code[:3])))
    list(result)
    return status[0]


class DecoyTests(unittest.TestCase):
    def setUp(self):
        self.calls = []

    def app(self, env, respond):
        self.calls.append(env["PATH_INFO"])
        respond("204 No Content", [])
        return [b""]

    def gate(self, **options):
        return guard.Guard(self.app, limit=1, window=60, decoy_paths=["/lab-token"], **options)

    def test_loopback_no_app_no_retry_no_peer_data(self):
        gate = self.gate()
        with make_server("127.0.0.1", 0, gate) as server:
            thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
            thread.start()
            try:
                for path, code in (("/lab-token?demo=1", 404), ("/normal", 204),
                                   ("/lab-token", 404), ("/normal", 429)):
                    client = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
                    try:
                        client.request("GET", path)
                        response = client.getresponse()
                        self.assertEqual(response.status, code)
                        self.assertEqual(response.read(), b"")
                        if code == 404:
                            self.assertEqual(response.getheader("Cache-Control"), "no-store")
                            self.assertIsNone(response.getheader("Retry-After"))
                    finally:
                        client.close()
            finally:
                server.shutdown()
                thread.join(3)
        self.assertEqual(self.calls, ["/normal"])
        self.assertIn('outcome="decoy"} 2', gate.metrics())
        alert = gate.pop_decoy_event()
        self.assertEqual(set(alert), {"event", "at", "count", "blocked"})
        self.assertEqual((alert["event"], alert["count"], alert["blocked"]), ("http_decoy", 2, True))
        self.assertIsNone(gate.pop_decoy_event())
        for sensitive in ("127.0.0.1", "lab-token", "demo"):
            self.assertNotIn(sensitive, json.dumps(alert) + gate.metrics())

    def test_exact_and_opt_in(self):
        gate = guard.Guard(self.app, limit=10, window=60, decoy_paths=("/lab-token",))
        for path in ("/lab-token/", "/lab-token/a", "/Lab-token", "/other"):
            self.assertEqual(call(gate, path), 204)
        default = guard.Guard(self.app, limit=1, window=60)
        self.assertEqual(call(default, "/lab-token"), 204)
        self.assertIsNone(default.pop_decoy_event())

    def test_observe_counts_once_and_forwards(self):
        gate = self.gate(observe_only=True, max_inflight=1)
        self.assertEqual(call(gate, "/lab-token"), 204)
        self.assertEqual(call(gate, "/normal"), 204)
        self.assertFalse(gate.pop_decoy_event()["blocked"])
        self.assertEqual(gate.snapshot()["would_block"], 1)
        self.assertEqual(gate.snapshot()["inflight"], 0)

    def test_mode_change_cannot_relabel_earlier_hits(self):
        shadow = self.gate(observe_only=True)
        self.assertEqual(call(shadow, "/lab-token"), 204)
        with self.assertRaises(AttributeError):
            shadow.observe_only = False
        enforced = self.gate()
        self.assertEqual(call(enforced, "/lab-token"), 404)
        self.assertFalse(shadow.pop_decoy_event()["blocked"])
        self.assertTrue(enforced.pop_decoy_event()["blocked"])

    def test_aggregates_without_readiness_or_quota(self):
        gate = self.gate(ready=lambda: self.fail("readiness called"), max_inflight=1)
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(list(pool.map(lambda _: call(gate, "/lab-token"), range(80))), [404] * 80)
        self.assertEqual(gate.pop_decoy_event()["count"], 80)
        self.assertEqual(gate.snapshot()["inflight"], 0)
        self.assertFalse(self.calls)

    def test_rejects_ambiguous_configuration(self):
        for paths in (None, "/single", ["."], ["/."], ["/../a"], ["/"], ["//a"], ["/a/./b"],
                      ["/a#"], ["/a?"], ["/a%2Fb"], ["/abc\n"], [1], ["/" + "a" * 256],
                      [f"/{i}" for i in range(65)]):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                guard.Guard(self.app, limit=1, window=60, decoy_paths=paths)

    def test_shared_policy_and_asgi_precedence(self):
        async def check(config):
            async def unexpected(*args):
                self.fail("ASGI app or request body reached")

            async def send(message):
                sent.append(message)

            gate = guard.ASGIGuard(unexpected, limit=1, window=60, **config,
                                   decoy_paths=("/lab-token",), max_inflight=1)
            sent = []
            with patch.object(gate, "_offload", side_effect=AssertionError):
                await gate({"type": "http", "path": "/lab-token"}, unexpected, send)
            self.assertEqual(sent[0]["status"], 404)
            self.assertEqual(dict(sent[0]["headers"]), {b"cache-control": b"no-store",
                                                       b"content-length": b"0"})
            self.assertEqual(sent[1]["body"], b"")
            self.assertEqual(gate.snapshot()["inflight"], 0)
            self.assertTrue(gate.pop_decoy_event()["blocked"])

        with tempfile.TemporaryDirectory() as directory:
            config = {"database": Path(directory).resolve() / "quota.db", "key": os.urandom(32)}
            self.gate(**config)
            asyncio.run(check(config))
            with self.assertRaises(ValueError):
                guard.Guard(self.app, limit=1, window=60, **config)
