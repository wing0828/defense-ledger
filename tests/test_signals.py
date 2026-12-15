import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from time import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/defense-ledger/scripts"))
import signals

sys.path.pop(0)

CANARY = "/private/unit/canary.txt"


def http(at=100, blocked=True):
    return {"event": "http_decoy", "at": at, "count": 4, "blocked": blocked}


def windows(**changes):
    return {"event": "windows_4663", "at": 100, "path": CANARY,
            "object_type": "File", "access_mask": "0x81"} | changes


def mac(**changes):
    return {"event": "macos_open", "at": 100, "path": CANARY, "path_truncated": False} | changes


class SignalTests(unittest.TestCase):
    def setUp(self):
        self.feed = signals.Signals(CANARY, window=10)

    def test_scoped_exact_match_and_no_private_fields(self):
        for other in (windows(path=CANARY + ".old"), windows(access_mask="0x80"),
                      windows(object_type="Key"), mac(path=CANARY.upper()), mac(path_truncated=True)):
            self.assertIsNone(self.feed.accept(other, now=100))
        for event in (mac(), windows(), {"event": "canary_changed", "at": 100}):
            alert = self.feed.accept(event, now=100)
            self.assertEqual(alert["decision"], "REVIEW")
            self.assertNotIn(CANARY, json.dumps(alert))
        alert = self.feed.accept(http(blocked=False), now=100)
        self.assertEqual(alert["decision"], "ESCALATE")
        self.assertEqual(alert["families"], ["file", "http"])
        self.assertFalse(alert["blocked"])
        self.assertEqual(alert["count"], 4)

    def test_one_family_does_not_corroborate_itself(self):
        self.assertEqual(self.feed.accept(http(), now=100)["decision"], "REVIEW")
        self.assertEqual(self.feed.accept(http(at=101), now=101)["decision"], "REVIEW")
        self.assertEqual(self.feed.accept({"event": "mirror_restored", "at": 111},
                                          now=111)["decision"], "ESCALATE")
        self.assertEqual(self.feed.accept(mac(at=122), now=122)["decision"], "REVIEW")

    def test_weak_or_lifecycle_signals_do_not_escalate(self):
        for component in ("canary", "mirror"):
            self.assertIsNone(self.feed.accept({"event": component + "_ready", "at": 100}, now=100))
        self.feed.accept(http(), now=100)
        for kind in ("canary_access_hint", "canary_stopped", "mirror_stopped"):
            self.assertEqual(self.feed.accept({"event": kind, "at": 100}, now=100)["decision"], "REVIEW")
        self.assertEqual(self.feed.accept(http(), now=100)["decision"], "REVIEW")

    def test_malformed_and_stale_events(self):
        for item in (http(at=89), http(at=101), http(at=True), http(blocked=0),
                     http() | {"count": -1}, http() | {"headers": "private"}, windows(access_mask="1"),
                     mac(path_truncated="false"), {}, [], {"event": "other", "at": 100}):
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.feed.accept(item, now=100)
        self.assertEqual(self.feed.accept(mac(), now=100)["decision"], "REVIEW")

    def test_endpoint_requires_explicit_absolute_canary_path(self):
        for path in ("", "relative.txt", 1):
            with self.assertRaises(ValueError):
                signals.Signals(path)
        for item in (mac(), windows()):
            with self.assertRaises(ValueError):
                signals.Signals().accept(item, now=100)
        path = r"C:\private\canary.txt"
        feed = signals.Signals(path)
        self.assertEqual(feed.accept(windows(path=path), now=100)["decision"], "REVIEW")
        for size in (0, -1, True, 3601):
            with self.assertRaises(ValueError):
                signals.Signals(window=size)

    def test_out_of_order_delivery_cannot_erase_a_recent_signal(self):
        self.feed.accept(http(100), now=100)
        self.feed.accept(http(95), now=101)
        self.assertEqual(self.feed.accept(mac(at=110), now=110)["decision"], "ESCALATE")

    def test_stream_recovers_after_invalid_input_without_echo(self):
        now = int(time())
        lines = [b"x" * 20000, b"\xff", b'{"event":"private","event":"mirror_restored","at":1}',
                 json.dumps(mac(at=now)).encode(), json.dumps(http(now)).encode()]
        run = subprocess.run(
            [sys.executable, "-I", signals.__file__, "correlate", "--canary", CANARY],
            input=b"\n".join(lines), timeout=10, capture_output=True, check=False)
        self.assertEqual(run.returncode, 2)
        self.assertNotIn(b"private", run.stdout + run.stderr)
        self.assertEqual([json.loads(row)["decision"] for row in run.stdout.splitlines()],
                         ["REVIEW", "ESCALATE"])
        self.assertEqual(len(run.stderr.splitlines()), 3)


class CanaryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.directory = self.root / "new"
        self.target = self.directory / "canary.txt"

    def watch(self, mutate):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr), patch.object(signals, "sleep", mutate):
            code = signals.watch(self.directory)
        self.assertNotIn(str(self.root), stdout.getvalue() + stderr.getvalue())
        return code, [json.loads(line)["event"] for line in stdout.getvalue().splitlines()]

    def test_preserves_edits_and_stops(self):
        def change(_):
            self.target.write_bytes(b"preserve")

        self.assertEqual(self.watch(change), (3, ["canary_ready", "canary_changed"]))
        self.assertEqual(self.target.read_bytes(), b"preserve")
        self.assertEqual(self.watch(change), (2, ["canary_stopped"]))
        self.assertEqual(self.target.read_bytes(), b"preserve")

    def test_metadata_only_access_hint_then_removal(self):
        ticks = iter(range(2))

        def touch(_):
            if next(ticks) == 0:
                info = self.target.stat()
                os.utime(self.target, ns=(info.st_atime_ns + 5_000_000_000, info.st_mtime_ns))
            else:
                self.target.unlink()

        self.assertEqual(self.watch(touch), (3, ["canary_ready", "canary_access_hint", "canary_changed"]))

    def test_directory_replacement(self):
        def change(_):
            self.directory.rename(self.root / "old")
            self.directory.mkdir()
            self.target.write_text("other")

        self.assertEqual(self.watch(change), (3, ["canary_ready", "canary_changed"]))
        self.assertEqual(self.target.read_text(), "other")
