"""Exercise the bundled controls with no server, network or user files."""
import hashlib
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard
from mirror import Mirror
sys.path.pop(0)


def verify(condition):
    if not condition:
        raise RuntimeError("Self-check failed")


def application(environ, start_response):
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [b"demo"]


def main():
    states = iter([True, False, True, True])
    gate = guard.Guard(application, limit=1, window=2, cooldown=2, ready=lambda: next(states))
    responses = []
    with patch.object(guard, "monotonic") as clock:
        for now in (0, 1, 2, 4, 6):
            clock.return_value = now
            gate({"REMOTE_ADDR": "192.0.2.1"}, lambda status, _: responses.append(status[:3]))
    verify(responses == ["200", "429", "503", "503", "200"])
    print("PASS request limit, pause, recovery:", " -> ".join(responses))
    with TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / "sample.txt"
        source.write_bytes(b"approved demo")
        copy = Mirror(source, root / "copy", hashlib.sha256(b"approved demo").hexdigest())
        copy.target.write_bytes(b"changed demo")
        verify(copy.check() and copy.target.read_bytes() == b"approved demo")
        verify(source.read_bytes() == b"approved demo")
    print("PASS temporary copy restored. No live controls installed.")


if __name__ == "__main__":
    main()
