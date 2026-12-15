"""Opt-in WSGI rate gate with local readiness checks. Standard library only."""
from collections import Counter
from ipaddress import ip_address
from math import ceil
from threading import Lock
from time import monotonic


class Guard:
    """Use on one application per process. ready() must be a fast local boolean read."""

    def __init__(self, app, *, limit, window, capacity=4096, ready=None, cooldown=5):
        for value in (limit, window, capacity, cooldown):
            if type(value) is not int or not 1 <= value <= 1_000_000:
                raise ValueError("Expected positive integer policy values up to 1000000")
        if not callable(app) or (ready is not None and not callable(ready)):
            raise TypeError("Expected callable app and optional readiness function")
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

    def snapshot(self):
        """Process totals without request data or peer identifiers."""
        with self._lock:
            return dict(self._counts, paused=bool(self._successes_needed))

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

    def _decide(self, peer):
        now = monotonic()
        if now >= self._until:
            self._peers.clear()
            self._until = now + self.window
        wait = ceil(self._until - now)
        if self._peers[peer] >= self.limit:
            self._counts["limited"] += 1
            return "429 Too Many Requests", wait
        if peer not in self._peers and len(self._peers) >= self.capacity:
            self._counts["capacity"] += 1
            return "503 Service Unavailable", wait
        self._peers[peer] += 1
        delay = self._service_delay(now)
        if delay:
            self._counts["unready"] += 1
            return "503 Service Unavailable", delay
        self._counts["allowed"] += 1
        return None

    def __call__(self, environ, start_response):
        address = environ.get("REMOTE_ADDR")
        try:
            if not isinstance(address, str) or "%" in address:
                raise ValueError
            peer = ip_address(address)
            peer = getattr(peer, "ipv4_mapped", None) or peer
        except ValueError:
            with self._lock:
                self._counts["invalid_peer"] += 1
            decision = ("503 Service Unavailable", 1)
        else:
            with self._lock:
                decision = self._decide(peer)
        if decision is None:
            return self.app(environ, start_response)
        status, delay = decision
        start_response(status, [("Retry-After", str(delay)), ("Cache-Control", "no-store"),
                                ("Content-Length", "0")])
        return [b""]
