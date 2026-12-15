import asyncio
import multiprocessing
import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from threading import Event, get_ident
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/defense-ledger/scripts"))
import guard
sys.path.pop(0)


def backend(environ, start_response):
    start_response("200 OK", [])
    return [b"served"]


def status(gate, peer="192.0.2.70"):
    codes = []
    gate({"REMOTE_ADDR": peer}, lambda line, _: codes.append(int(line[:3])))
    return codes[0]


def worker(policy, barrier, results):
    gate = guard.Guard(backend, **policy)
    barrier.wait(timeout=25)
    results.put([status(gate) for _ in range(10)])


class SharedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name).resolve() / "할당량 #1.sqlite"
        self.policy = dict(database=self.path, key=os.urandom(32), limit=2, window=120)

    def make(self, **kwargs):
        return guard.Guard(backend, **(self.policy | kwargs))

    def test_four_processes_one_budget(self):
        self.policy["limit"] = 7
        ctx = multiprocessing.get_context("spawn")
        barrier, results = ctx.Barrier(4), ctx.Queue()
        workers = [ctx.Process(target=worker, args=(self.policy, barrier, results)) for _ in range(4)]
        try:
            for proc in workers:
                proc.start()
            codes = [n for _ in workers for n in results.get(timeout=35)]
            for proc in workers:
                proc.join(timeout=10)
                self.assertEqual(proc.exitcode, 0)
            self.assertEqual(codes.count(200), 7)
            self.assertEqual(codes.count(429) + codes.count(503), 33)
            self.assertEqual(status(self.make()), 429)
        finally:
            for proc in workers:
                if proc.is_alive():
                    proc.terminate()
                    proc.join()
            results.close()

    def test_restart_and_mapped_ipv4(self):
        self.assertEqual(status(self.make()), 200)
        self.assertEqual(status(self.make(), "::ffff:192.0.2.70"), 200)
        self.assertEqual(status(self.make()), 429)
        self.assertEqual(status(self.make(), "2001:db8::9"), 200)

    def test_missing_live_file_does_not_reset(self):
        gate = self.make()
        self.path.rename(self.path.with_suffix(".old"))
        self.assertEqual(status(gate), 503)
        self.assertFalse(self.path.exists())
        self.assertEqual(gate.snapshot()["store_error"], 1)

    def test_locked_store_and_recovery(self):
        gate = self.make()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("BEGIN IMMEDIATE")
            self.assertEqual(status(gate), 503)
            db.rollback()
        self.assertEqual(status(gate), 200)
        self.assertEqual(gate.snapshot()["store_error"], 1)

    def test_policy_drift_refused(self):
        self.make()
        for patch_values in (dict(key=os.urandom(32)), dict(window=1), dict(capacity=7),
                             dict(limit=99), dict(observe_only=True)):
            with self.assertRaises(ValueError):
                self.make(**patch_values)

    def test_invalid_configuration(self):
        for change in (dict(key=b"short"), dict(key=None), dict(database=None),
                       dict(database="relative.db"), dict(observe_only=1)):
            with self.assertRaises(ValueError):
                self.make(**change)
        self.assertFalse(self.path.exists())

    def test_unrelated_database_refused(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE unrelated (item TEXT)")
        with self.assertRaises(ValueError):
            self.make()

    @patch.object(guard, "time")
    def test_epoch_rotation_capacity_and_privacy(self, clock):
        clock.return_value = 1000.0
        gate = self.make(capacity=1)
        self.assertEqual(status(gate), 200)
        self.assertEqual(status(gate, "192.0.2.2"), 503)

        def token():
            with closing(sqlite3.connect(self.path)) as db:
                return db.execute("SELECT token FROM hits").fetchone()[0]

        first = token()
        self.assertEqual(len(first), 32)
        self.assertNotIn(b"192.0.2.70", self.path.read_bytes())
        self.assertNotIn(self.policy["key"], self.path.read_bytes())
        clock.return_value = 999.0
        self.assertEqual(status(gate), 503)
        clock.return_value = 1120.0
        self.assertEqual(status(gate), 200)
        self.assertNotEqual(first, token())
        clock.return_value = 1240.0
        self.assertEqual(status(gate, "192.0.2.2"), 200)

    def test_observe_only_never_rejects(self):
        gate = self.make(limit=1, observe_only=True)
        self.assertEqual([status(gate), status(gate), status(gate, None)], [200] * 3)
        self.assertEqual(gate.snapshot()["would_block"], 2)
        self.assertEqual(gate.snapshot()["limited"], 1)
        self.assertEqual(gate.snapshot()["allowed"], 1)


async def async_backend(scope, receive, send):
    await send({"type": "http.response.start", "status": 204, "headers": []})
    await send({"type": "http.response.body", "body": b""})


async def exchange(app, client=("192.0.2.70", 1234)):
    sent = []

    async def send(event):
        sent.append(event)

    async def receive():
        raise AssertionError("No body should be consumed")

    await app({"type": "http", "client": client}, receive, send)
    return sent


class AsyncTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.policy = dict(database=Path(temp.name).resolve() / "quota.sqlite",
                           key=os.urandom(32), limit=1, window=120)

    async def test_protocol_and_retry(self):
        gate = guard.ASGIGuard(async_backend, limit=1, window=60)
        self.assertEqual((await exchange(gate))[0]["status"], 204)
        start, body = await exchange(gate)
        self.assertEqual(start["status"], 429)
        self.assertGreater(int(dict(start["headers"])[b"retry-after"]), 0)
        self.assertEqual(dict(start["headers"])[b"cache-control"], b"no-store")
        self.assertEqual(body, {"type": "http.response.body", "body": b""})
        self.assertEqual((await exchange(gate, None))[0]["status"], 503)

    async def test_shared_across_wsgi_and_asgi(self):
        self.assertEqual(status(guard.Guard(backend, **self.policy)), 200)
        gate = guard.ASGIGuard(async_backend, **self.policy)
        self.assertEqual((await exchange(gate))[0]["status"], 429)

    async def test_lifespan_and_websocket_pass_through(self):
        scopes = []

        async def other(scope, receive, send):
            scopes.append(scope["type"])

        gate = guard.ASGIGuard(other, limit=1, window=60)
        for kind in ("lifespan", "websocket"):
            await gate({"type": kind}, None, None)
        self.assertEqual(scopes, ["lifespan", "websocket"])
        self.assertNotIn("allowed", gate.snapshot())

    async def test_async_observation(self):
        gate = guard.ASGIGuard(async_backend, limit=1, window=60, observe_only=True)
        for _ in range(2):
            self.assertEqual((await exchange(gate))[0]["status"], 204)
        self.assertEqual(gate.snapshot()["would_block"], 1)

    async def test_cancelled_pending_work_keeps_slot(self):
        gate = guard.ASGIGuard(async_backend, max_pending=1, **self.policy)
        entered, release = Event(), Event()
        loop_thread = get_ident()

        def hold(peer):
            self.assertNotEqual(loop_thread, get_ident())
            entered.set()
            release.wait(timeout=5)
            return None

        with patch.object(gate._shared, "take", hold):
            first = asyncio.create_task(exchange(gate))
            try:
                self.assertTrue(await asyncio.to_thread(entered.wait, 3))
                first.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await first
                self.assertEqual((await exchange(gate))[0]["status"], 503)
                self.assertEqual(gate.snapshot()["overloaded"], 1)
            finally:
                release.set()
            for _ in range(100):
                await asyncio.sleep(0.01)
                if (await exchange(gate))[0]["status"] == 204:
                    break
            else:
                self.fail("Slot did not reopen after worker completed")

    async def test_inflight_cancel_reopens_capacity(self):
        started = asyncio.Event()

        async def slow(scope, receive, send):
            started.set()
            await asyncio.Event().wait()

        gate = guard.ASGIGuard(slow, limit=50, window=60, max_inflight=1)
        pending = asyncio.create_task(exchange(gate))
        await asyncio.wait_for(started.wait(), 3)
        try:
            self.assertEqual((await exchange(gate))[0]["status"], 503)
            self.assertEqual(gate.snapshot()["busy"], 1)
        finally:
            pending.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await pending
        self.assertEqual(gate.snapshot()["inflight"], 0)


class StreamingTests(unittest.TestCase):
    def setUp(self):
        self.gate = guard.Guard(backend, limit=100, window=60, max_inflight=1)

    def begin(self, gate=None):
        codes = []
        body = (gate or self.gate)({"REMOTE_ADDR": "192.0.2.70"},
                                   lambda code, _: codes.append(code[:3]))
        return codes[0], body

    def test_busy_until_stream_finishes(self):
        code, body = self.begin()
        self.assertEqual(code, "200")
        self.assertEqual(self.begin()[0], "503")
        self.assertIn("defense_ledger_inflight 1\n", self.gate.metrics())
        self.assertEqual(list(body), [b"served"])
        body.close()
        self.assertEqual(self.gate.snapshot()["inflight"], 0)
        code, other = self.begin()
        self.assertEqual(code, "200")
        other.close()
        self.assertEqual(self.gate.snapshot()["inflight"], 0)

    def test_early_disconnect_closes_original_once(self):
        closed = []

        class Body:
            def __iter__(self):
                return self

            def __next__(self):
                return b"chunk"

            def close(self):
                closed.append(True)

        gate = guard.Guard(lambda env, start: Body(), limit=2, window=60, max_inflight=1)
        stream = gate({"REMOTE_ADDR": "::1"}, lambda *args: None)
        iterator = iter(stream)
        self.assertEqual(next(iterator), b"chunk")
        stream.close()
        iterator.close()
        self.assertEqual(closed, [True])
        self.assertEqual(gate.snapshot()["inflight"], 0)

    def test_app_and_stream_errors_release_capacity(self):
        def fail(env, start):
            raise RuntimeError

        def broken(env, start):
            yield b"start"
            raise RuntimeError

        for app in (fail, broken):
            gate = guard.Guard(app, limit=2, window=60, max_inflight=1)
            with self.assertRaises(RuntimeError):
                list(gate({"REMOTE_ADDR": "::1"}, lambda *args: None))
            self.assertEqual(gate.snapshot()["inflight"], 0)

    def test_metrics_fixed_cardinality_and_observation(self):
        gate = guard.Guard(backend, limit=2, window=60, max_inflight=1, observe_only=True)
        initial = gate.metrics()
        first, second, third = [self.begin(gate) for _ in range(3)]
        for code, stream in (first, second, third):
            self.assertEqual(code, "200")
            stream.close()
        text = gate.metrics()
        self.assertTrue(text.endswith("\n"))
        self.assertEqual(len(text.splitlines()), len(initial.splitlines()))
        self.assertIn('defense_ledger_decisions_total{outcome="busy"} 1\n', text)
        self.assertIn('defense_ledger_decisions_total{outcome="limited"} 1\n', text)
        self.assertIn("defense_ledger_would_block_total 2\n", text)
        self.assertIn("defense_ledger_observe_only 1\n", text)
        self.assertNotIn("192.0.2.70", text)
