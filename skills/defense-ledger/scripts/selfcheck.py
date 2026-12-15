"""Exercise bundled controls with synthetic requests and a disposable directory."""
import argparse
import asyncio
import hashlib
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard
from mirror import Mirror
from signals import Signals
sys.path.pop(0)


def verify(condition, name):
    if not condition:
        raise RuntimeError(f"Self-check failed: {name}")


def application(environ, start_response):
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [b"demo"]


def request(gate, path="/"):
    codes = []
    body = gate({"REMOTE_ADDR": "192.0.2.1", "PATH_INFO": path},
                lambda line, _: codes.append(int(line[:3])))
    list(body)
    return codes[0]


def recovery():
    states = iter([True, False, True, True])
    gate = guard.Guard(application, limit=1, window=2, cooldown=2, ready=lambda: next(states))
    responses = []
    with patch.object(guard, "monotonic") as clock:
        for now in (0, 1, 2, 4, 6):
            clock.return_value = now
            responses.append(request(gate))
    verify(responses == [200, 429, 503, 503, 200], "recovery")
    return responses


async def shared(root):
    config = dict(limit=2, window=60, key=os.urandom(32), database=root / "check.sqlite")
    codes = [request(guard.Guard(application, **config))]

    async def backend(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"demo"})

    async def collect(event):
        if event["type"] == "http.response.start":
            codes.append(event["status"])

    gate = guard.ASGIGuard(backend, **config)
    for _ in range(2):
        await gate({"type": "http", "client": ("192.0.2.1", 1234)}, None, collect)
    verify(codes == [200, 200, 429], "shared quota")
    return codes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    responses = recovery()
    shadow = guard.Guard(application, limit=1, window=60, observe_only=True)
    verify([request(shadow), request(shadow)] == [200, 200], "observe-only forwarding")
    verify(shadow.snapshot().get("would_block") == 1, "observe-only count")
    with TemporaryDirectory() as directory:
        root = Path(directory).resolve()
        codes = asyncio.run(shared(root))
        gate = guard.Guard(application, limit=1, window=60, decoy_paths=["/lab-token"])
        decoy = [request(gate, "/lab-token"), request(gate), request(gate)]
        verify(decoy == [404, 200, 429], "decoy precedence and quota isolation")
        feed = Signals()
        hit = gate.pop_decoy_event()
        verify(feed.accept(hit)["decision"] == "REVIEW" and hit["blocked"], "decoy event")
        source = root / "sample.txt"
        source.write_bytes(b"approved demo")
        copy = Mirror(source, root / "copy", hashlib.sha256(b"approved demo").hexdigest())
        copy.target.write_bytes(b"changed demo")
        verify(copy.check() and copy.target.read_bytes() == b"approved demo", "repair")
        verify(source.read_bytes() == b"approved demo", "source preservation")
        alert = feed.accept({"event": "mirror_restored", "at": hit["at"]})
        verify(alert["decision"] == "ESCALATE", "cross-signal triage")
    report = dict(synthetic=True, recovery=responses, shared=codes,
                  decoy=decoy, correlated=alert["decision"],
                  would_block=shadow.snapshot()["would_block"], repairs=copy.repairs)
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print("PASS recovery:", " -> ".join(map(str, responses)))
        print("PASS WSGI + ASGI:", " -> ".join(map(str, codes)))
        print("PASS observe-only: forwarded=2 would_block=1")
        print("PASS decoy:", " -> ".join(map(str, decoy)))
        print("PASS synthetic HTTP + recovery:", alert["decision"])
        print("PASS temporary copy restored. No live controls installed.")


if __name__ == "__main__":
    main()
