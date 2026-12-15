import hashlib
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

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/defense-ledger/scripts"
sys.path.insert(0, str(SCRIPTS))
import guard
import mirror
sys.path.pop(0)


def app(environ, start_response):
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [b"ok"]


def request(gate, peer="192.0.2.1", **headers):
    response = []
    body = gate(dict(REMOTE_ADDR=peer, **headers),
                lambda status, fields: response.extend([int(status[:3]), dict(fields)]))
    return (*response, b"".join(body))


class GuardTests(unittest.TestCase):
    def test_real_loopback_requests(self):
        gate = guard.Guard(app, limit=1, window=10)
        with make_server("127.0.0.1", 0, gate) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for expected in (200, 429):
                    client = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    try:
                        client.request("GET", "/")
                        response = client.getresponse()
                        self.assertEqual(response.status, expected)
                        self.assertEqual(response.read(), b"ok" if expected == 200 else b"")
                    finally:
                        client.close()
            finally:
                server.shutdown()
                thread.join(timeout=3)

    def test_untrusted_headers_and_mapped_address(self):
        gate = guard.Guard(app, limit=1, window=10)
        self.assertEqual(request(gate)[0], 200)
        status, fields, body = request(gate, "::ffff:192.0.2.1", HTTP_X_FORWARDED_FOR="192.0.2.2")
        self.assertEqual((status, body), (429, b""))
        self.assertEqual(fields["Cache-Control"], "no-store")
        self.assertEqual(request(gate, "2001:db8::1")[0], 200)
        self.assertNotIn("192.0.2", str(gate.snapshot()))

    @patch.object(guard, "monotonic")
    def test_capacity_and_window_recovery(self, clock):
        clock.return_value = 100
        gate = guard.Guard(app, limit=1, window=5, capacity=1)
        self.assertEqual(request(gate)[0], 200)
        self.assertEqual(request(gate, "192.0.2.2")[0], 503)
        clock.return_value = 104.9
        self.assertEqual(request(gate)[1]["Retry-After"], "1")
        clock.return_value = 105
        self.assertEqual(request(gate, "192.0.2.2")[0], 200)

    @patch.object(guard, "monotonic")
    def test_two_spaced_checks_after_last_failure(self, clock):
        states = iter([False, True, False, True, True])
        gate = guard.Guard(app, limit=20, window=60, ready=lambda: next(states), cooldown=5)
        for now in (0, 1, 5, 10, 15, 19):
            clock.return_value = now
            self.assertEqual(request(gate)[0], 503)
            self.assertTrue(gate.snapshot()["paused"])
        clock.return_value = 20
        self.assertEqual(request(gate)[0], 200)
        self.assertFalse(gate.snapshot()["paused"])
        self.assertEqual(gate.snapshot()["resumed"], 1)

    def test_bad_health_signal(self):
        for check in (lambda: "true", lambda: 1 / 0):
            gate = guard.Guard(app, limit=2, window=1, ready=check)
            self.assertEqual(request(gate)[0], 503)
        self.assertEqual(gate.snapshot()["check_errors"], 1)

    def test_invalid_peer_and_policy(self):
        gate = guard.Guard(app, limit=2, window=10)
        for peer in ("", "unknown", None, "fe80::1%zone"):
            self.assertEqual(request(gate, peer)[0], 503)
        for bad in (True, 0, -1, 1.5, 1_000_001):
            with self.assertRaises(ValueError):
                guard.Guard(app, limit=bad, window=5)

    def test_concurrent_limit(self):
        gate = guard.Guard(app, limit=7, window=60)
        with ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(lambda _: request(gate)[0], range(80)))
        self.assertEqual(results.count(200), 7)
        self.assertEqual(results.count(429), 73)


class MirrorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "notice.txt"
        self.source.write_bytes(b"approved")
        self.pin = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.directory = self.root / "managed"

    def create(self):
        return mirror.Mirror(self.source, self.directory, self.pin)

    def test_restore_from_memory_after_source_change(self):
        copy = self.create()
        self.assertFalse(copy.check())
        self.source.write_bytes(b"later")
        copy.target.write_bytes(b"changed")
        self.assertTrue(copy.check())
        self.assertEqual(copy.target.read_bytes(), b"approved")
        self.assertEqual(self.source.read_bytes(), b"later")
        copy.target.unlink()
        self.assertTrue(copy.check())
        self.assertEqual(copy.target.read_bytes(), b"approved")

    def test_refuse_invalid_pin_or_size_before_writing(self):
        self.source.write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            self.create()
        self.assertFalse(self.directory.exists())
        with patch.object(mirror, "MAX_BYTES", 2):
            self.pin = hashlib.sha256(self.source.read_bytes()).hexdigest()
            with self.assertRaises(ValueError):
                self.create()
        self.assertFalse(self.directory.exists())

    def test_existing_directory_refused(self):
        self.directory.mkdir()
        with self.assertRaises(FileExistsError):
            self.create()

    def test_stop_after_three_repairs(self):
        copy = self.create()
        for _ in range(3):
            copy.target.unlink()
            self.assertTrue(copy.check())
        copy.target.write_bytes(b"investigate")
        with self.assertRaises(ValueError):
            copy.check()
        self.assertEqual(copy.target.read_bytes(), b"investigate")

    def test_replacement_during_open_refused(self):
        copy = self.create()
        replacement = self.root / "replacement"
        replacement.write_bytes(b"not the inspected file")
        original_open = os.open

        def swapped(path, flags):
            replacement.replace(path)
            return original_open(path, flags)

        with patch.object(mirror.os, "open", swapped), self.assertRaises(ValueError):
            copy.check()
        self.assertEqual(copy.target.read_bytes(), b"not the inspected file")

    def test_link_refused(self):
        copy = self.create()
        copy.target.unlink()
        os.link(self.source, copy.target)
        with self.assertRaises(ValueError):
            copy.check()
        self.assertEqual(self.source.read_bytes(), b"approved")

    def test_symlink_refused(self):
        copy = self.create()
        copy.target.unlink()
        try:
            copy.target.symlink_to(self.source)
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                self.skipTest("Windows symlink privilege unavailable")
            raise
        with self.assertRaises(ValueError):
            copy.check()

    def test_moved_directory_refused(self):
        copy = self.create()
        self.directory.rename(self.root / "old")
        self.directory.mkdir()
        with self.assertRaises(ValueError):
            copy.check()
        self.assertFalse(copy.target.exists())

    def test_atomic_failure_preserves_current_file(self):
        copy = self.create()
        copy.target.write_bytes(b"current")
        with patch.object(mirror.os, "replace", side_effect=OSError):
            with self.assertRaises(OSError):
                copy.check()
        self.assertEqual(copy.target.read_bytes(), b"current")
        self.assertEqual(list(self.directory.iterdir()), [copy.target])
