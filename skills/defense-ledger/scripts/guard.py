"""Opt-in WSGI and ASGI HTTP rate gate with local readiness checks. Standard library only."""
import asyncio
import hmac
import re
import sqlite3
from collections import Counter
from contextlib import closing
from http import HTTPStatus
from ipaddress import ip_address
from math import ceil, isfinite
from pathlib import Path
from threading import BoundedSemaphore, Lock
from time import monotonic, time


def _decoys(paths):
    if not isinstance(paths, (list, tuple, set, frozenset)) or len(paths) > 64:
        raise ValueError("Use a collection of at most 64 exact decoy paths")
    for path in paths:
        if (not isinstance(path, str) or len(path) > 256
                or not re.fullmatch(r"(?:/[A-Za-z0-9._~-]+)+/?", path)
                or any(part in (".", "..") for part in path.split("/"))):
            raise ValueError("Use a non-root ASCII decoy path without escapes or dot segments")
    return frozenset(paths)


class _SharedWindow:
    """One private SQLite file per service/policy on a single host."""

    def __init__(self, database, key, limit, window, capacity, observe_only, decoys):
        if not isinstance(key, bytes) or len(key) < 32:
            raise ValueError("Provide at least 32 random key bytes")
        path = Path(database)
        if not path.is_absolute() or path.is_symlink():
            raise ValueError("Use an absolute local path in a private directory")
        self._uri = path.as_uri() + "?mode=rw"
        self._key = key
        config = f"v1:{limit}:{window}:{capacity}:{observe_only}".encode()
        if decoys:
            config += b"\n" + "\n".join(sorted(decoys)).encode("ascii")
        self._policy = hmac.digest(key, config, "sha256")
        self.limit, self.window, self.capacity = limit, window, capacity
        with closing(sqlite3.connect(path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not tables:
                db.execute("CREATE TABLE ledger (policy BLOB PRIMARY KEY, started REAL, peers INTEGER)")
                db.execute("CREATE TABLE hits (token BLOB PRIMARY KEY, total INTEGER) WITHOUT ROWID")
                db.execute("INSERT INTO ledger VALUES (?, ?, 0)", (self._policy, time()))
            elif tables != {"ledger", "hits"} or self._state(db) is None:
                raise ValueError("Incompatible database, key or policy")

    def _state(self, db):
        return db.execute("SELECT started, peers FROM ledger WHERE policy=?", (self._policy,)).fetchone()

    def take(self, peer):
        # Never create a new quota if the live database disappears.
        with closing(sqlite3.connect(self._uri, uri=True, timeout=0.1)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            state = self._state(db)
            if state is None:
                raise sqlite3.DatabaseError("Policy mismatch")
            started, peers = state
            now = time()
            if (not isinstance(started, float) or not isfinite(started) or now < started
                    or not isinstance(peers, int) or not 0 <= peers <= self.capacity):
                raise sqlite3.DatabaseError("Invalid clock or quota state")
            if now >= started + self.window:
                db.execute("DELETE FROM hits")
                db.execute("UPDATE ledger SET started=?, peers=0", (now,))
                started, peers = now, 0
            wait = max(1, ceil(started + self.window - now))
            token = hmac.digest(self._key, started.hex().encode() + b":" + peer.packed, "sha256")
            row = db.execute("SELECT total FROM hits WHERE token=?", (token,)).fetchone()
            if row is None:
                if peers >= self.capacity:
                    return "capacity", wait
                db.execute("INSERT INTO hits VALUES (?, 1)", (token,))
                db.execute("UPDATE ledger SET peers=peers+1")
            elif not isinstance(row[0], int) or row[0] < 1:
                raise sqlite3.DatabaseError("Invalid hit count")
            elif row[0] >= self.limit:
                return "limited", wait
            else:
                db.execute("UPDATE hits SET total=total+1 WHERE token=?", (token,))
            return None


class _Response:
    """Keep the WSGI slot until exhaustion, error or early server close."""

    def __init__(self, body, release):
        self.body = body
        self.release = release

    def __iter__(self):
        try:
            # Delegating close via yield-from would close a self-iterator twice.
            for part in self.body:  # noqa: UP028
                yield part
        finally:
            self.close()

    def close(self):
        if self.release is not None:
            release, self.release = self.release, None
            try:
                close = getattr(self.body, "close", None)
                if close:
                    close()
            finally:
                release()


class Guard:
    """Use on one application per process. ready() must be a fast local boolean read."""

    def __init__(self, app, *, limit, window, capacity=4096, ready=None, cooldown=5,
                 database=None, key=None, observe_only=False, max_inflight=None, decoy_paths=()):
        for value in (limit, window, capacity, cooldown):
            if type(value) is not int or not 1 <= value <= 1_000_000:
                raise ValueError("Expected positive integer policy values up to 1000000")
        if not callable(app) or (ready is not None and not callable(ready)):
            raise TypeError("Expected callable app and optional readiness function")
        if type(observe_only) is not bool or (database is None) != (key is None):
            raise ValueError("Use a boolean observe_only and supply database and key together")
        if max_inflight is not None and (type(max_inflight) is not int or max_inflight < 1):
            raise ValueError("max_inflight must be a positive integer")
        self.max_inflight = max_inflight
        self._inflight = 0
        self._decoys = _decoys(decoy_paths)
        self._decoy_hits = 0
        self._last_hit = 0
        self._shared = None
        if database is not None:
            self._shared = _SharedWindow(database, key, limit, window, capacity,
                                         observe_only, self._decoys)
        self._observe_only = observe_only
        self.app = app
        self.limit = limit
        self.window = window
        self.capacity = capacity
        self.ready = ready
        self.cooldown = cooldown
        self._lock = Lock()
        self._until = 0
        self._peers = Counter()
        self._counts = Counter()
        self._next_check = 0
        self._successes_needed = 0

    @property
    def observe_only(self):
        """Keep batches and the shared database bound to one configured mode."""
        return self._observe_only

    def snapshot(self):
        """Process totals without request data or peer identifiers."""
        with self._lock:
            return dict(self._counts, paused=bool(self._successes_needed),
                        observe_only=self.observe_only, inflight=self._inflight)

    def pop_decoy_event(self):
        """Drain one per-worker batch without doing I/O inside the request handler."""
        with self._lock:
            if not self._decoy_hits:
                return None
            hits, self._decoy_hits = self._decoy_hits, 0
            return {"event": "http_decoy", "count": hits, "at": self._last_hit,
                    "blocked": not self.observe_only}

    def metrics(self):
        """Prometheus text, per process. No endpoint or unbounded labels."""
        data = self.snapshot()
        lines = ["# TYPE defense_ledger_decisions_total counter"]
        for outcome in ("allowed", "limited", "busy", "unready", "capacity", "invalid_peer",
                        "store_error", "overloaded", "decoy"):
            lines.append(f'defense_ledger_decisions_total{{outcome="{outcome}"}} {data.get(outcome, 0)}')
        for key in ("paused", "observe_only", "inflight"):
            lines.extend([f"# TYPE defense_ledger_{key} gauge", f"defense_ledger_{key} {int(data[key])}"])
        for key in ("would_block", "check_errors", "resumed"):
            lines.extend([f"# TYPE defense_ledger_{key}_total counter",
                          f"defense_ledger_{key}_total {data.get(key, 0)}"])
        return "\n".join(lines) + "\n"

    def _service_delay(self, now):
        if self.ready is None:
            return 0
        if now < self._next_check:
            return ceil(self._next_check - now)
        try:
            healthy = self.ready() is True
        except Exception:
            self._counts["check_errors"] += 1
            healthy = False
        if not healthy:
            self._successes_needed = 2
        elif self._successes_needed:
            self._successes_needed -= 1
            if not self._successes_needed:
                self._counts["resumed"] += 1
        if self._successes_needed:
            self._next_check = now + self.cooldown
            return self.cooldown
        return 0

    def _local_take(self, peer, now):
        if now >= self._until:
            self._peers.clear()
            self._until = now + self.window
        wait = ceil(self._until - now)
        if self._peers[peer] >= self.limit:
            return "limited", wait
        if peer not in self._peers and len(self._peers) >= self.capacity:
            return "capacity", wait
        self._peers[peer] += 1
        return None

    def _enter(self, rejection):
        with self._lock:
            if rejection is None:
                delay = self._service_delay(monotonic())
                if delay:
                    rejection = "unready", delay
                elif self.max_inflight and self._inflight >= self.max_inflight:
                    rejection = "busy", 1
            if rejection is not None:
                reason, wait = rejection
                self._counts[reason] += 1
                if reason == "decoy":
                    self._decoy_hits += 1
                    self._last_hit = int(time())
                if not self.observe_only:
                    return {"decoy": 404, "limited": 429}.get(reason, 503), wait
                self._counts["would_block"] += 1
            else:
                self._counts["allowed"] += 1
            if self.max_inflight:
                self._inflight += 1
        return None

    def _leave(self):
        with self._lock:
            self._inflight -= 1

    def _check(self, address):
        try:
            if not isinstance(address, str) or "%" in address:
                raise ValueError
            peer = ip_address(address)
            peer = getattr(peer, "ipv4_mapped", None) or peer
        except ValueError:
            return "invalid_peer", 1

        if self._shared:
            try:
                return self._shared.take(peer)
            except sqlite3.Error:
                return "store_error", 1
        with self._lock:
            return self._local_take(peer, monotonic())

    def __call__(self, environ, start_response):
        if self._decoys and environ.get("PATH_INFO") in self._decoys:
            decision = self._enter(("decoy", None))
        else:
            decision = self._enter(self._check(environ.get("REMOTE_ADDR")))
        if decision is None:
            if not self.max_inflight:
                return self.app(environ, start_response)
            try:
                return _Response(self.app(environ, start_response), self._leave)
            except BaseException:
                self._leave()
                raise
        code, delay = decision
        headers = [("Cache-Control", "no-store"), ("Content-Length", "0")]
        if delay is not None:
            headers.append(("Retry-After", str(delay)))
        start_response(f"{code} {HTTPStatus(code).phrase}", headers)
        return [b""]


class ASGIGuard(Guard):
    """HTTP-only ASGI middleware. Other scopes are passed through unchanged."""

    def __init__(self, app, *, max_pending=32, **policy):
        if type(max_pending) is not int or not 1 <= max_pending <= 4096:
            raise ValueError("max_pending must be between 1 and 4096")
        super().__init__(app, **policy)
        self._slots = BoundedSemaphore(max_pending)

    async def _offload(self, address):
        if not self._slots.acquire(blocking=False):
            return "overloaded", 1
        try:
            future = asyncio.get_running_loop().run_in_executor(None, self._check, address)
        except BaseException:
            self._slots.release()
            raise
        # A cancelled client must not free a slot while SQLite is still running.
        future.add_done_callback(lambda _: self._slots.release())
        return await asyncio.shield(future)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        client = scope.get("client")
        address = client[0] if isinstance(client, (tuple, list)) and client else None
        if self._decoys and scope.get("path") in self._decoys:
            decision = "decoy", None
        elif self._shared:
            decision = await self._offload(address)
        else:
            decision = self._check(address)
        decision = self._enter(decision)
        if decision is None:
            try:
                return await self.app(scope, receive, send)
            finally:
                if self.max_inflight:
                    self._leave()
        code, delay = decision
        headers = [(b"cache-control", b"no-store"), (b"content-length", b"0")]
        if delay is not None:
            headers.append((b"retry-after", str(delay).encode("ascii")))
        await send({"type": "http.response.start", "status": code, "headers": headers})
        await send({"type": "http.response.body", "body": b""})
