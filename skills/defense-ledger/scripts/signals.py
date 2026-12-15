"""Watch a new disposable canary or correlate a single service's private JSONL feed."""
import argparse
import json
import os
import re
import sys
from pathlib import Path, PurePosixPath, PureWindowsPath
from time import sleep, time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mirror import require_private

sys.path.pop(0)


def _emit(event):
    print(json.dumps({"event": event, "at": int(time())}), flush=True)


def watch(directory):
    """Never open the canary for reading, restore it or follow a replacement."""
    try:
        directory.mkdir(mode=0o700)
        parent = directory.lstat()
        require_private(parent)
        path = directory / "canary.txt"
        with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as stream:
            stream.write(b"Defense Ledger local test marker. No credentials or personal data.\n")
        original = path.lstat()
        require_private(original)
        accessed = original.st_atime_ns
        _emit("canary_ready")
        while True:
            sleep(1)
            try:
                current = directory.lstat()
                if not os.path.samestat(current, parent):
                    break
                require_private(current)
                info = path.lstat()
                if (not os.path.samestat(info, original) or info.st_nlink != 1
                        or info.st_size != original.st_size or info.st_mtime_ns != original.st_mtime_ns):
                    break
                require_private(info)
            except (FileNotFoundError, ValueError):
                break
            if info.st_atime_ns != accessed:
                accessed = info.st_atime_ns
                _emit("canary_access_hint")
        _emit("canary_changed")
        return 3
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as error:
        _emit("canary_stopped")
        print("Watch stopped.", type(error).__name__, file=sys.stderr)
        return 2


class Signals:
    """Bounded to three latest timestamps. One trusted service/host per instance."""

    def __init__(self, canary=None, window=60):
        if canary is not None and (not isinstance(canary, str) or not (
                PurePosixPath(canary).is_absolute() or PureWindowsPath(canary).is_absolute())):
            raise ValueError("Provide the exact absolute canary path from your collector")
        if type(window) is not int or not 1 <= window <= 3600:
            raise ValueError("Window must be 1 to 3600 seconds")
        self.canary = canary
        self.window = window
        self.latest = {}

    def accept(self, row, *, now=None):
        """Return a path-free alert, ignore out-of-scope records and reject bad input."""
        now = int(time()) if now is None else now
        if not isinstance(row, dict):
            raise ValueError("Expected an event object")
        kind, at = row.get("event"), row.get("at")
        if type(at) is not int or not now - self.window <= at <= now:
            raise ValueError("Invalid or stale timestamp")
        fields = row.keys() - {"event", "at"}
        alert = {"event": kind, "at": at, "decision": "REVIEW"}
        if kind in ("windows_4663", "macos_open") and self.canary is None:
            raise ValueError("Endpoint events require an explicit canary path")
        if kind == "http_decoy":
            if (fields != {"count", "blocked"} or type(row["blocked"]) is not bool
                    or type(row["count"]) is not int or row["count"] < 1):
                raise ValueError("Invalid decoy batch")
            alert.update(count=row["count"], blocked=row["blocked"])
            family = "http"
        elif kind == "windows_4663":
            if (fields != {"object_type", "access_mask", "path"}
                    or not isinstance(row["object_type"], str) or not isinstance(row["path"], str)
                    or not isinstance(row["access_mask"], str)
                    or not re.fullmatch(r"0[xX][0-9a-fA-F]{1,8}", row["access_mask"])):
                raise ValueError("Invalid 4663 projection")
            if (row["object_type"] != "File" or row["path"] != self.canary
                    or not int(row["access_mask"], 16) & 1):
                return None
            family = "file"
        elif kind == "macos_open":
            if (fields != {"path", "path_truncated"} or type(row["path_truncated"]) is not bool
                    or not isinstance(row["path"], str)):
                raise ValueError("Invalid NOTIFY_OPEN projection")
            if row["path_truncated"] or row["path"] != self.canary:
                return None
            family = "file"
        elif fields:
            raise ValueError("Unexpected fields")
        elif kind in ("mirror_ready", "canary_ready"):
            return None
        elif kind in ("canary_access_hint", "mirror_stopped", "canary_stopped"):
            return alert
        elif kind in ("canary_changed", "mirror_restored"):
            family = "file" if kind == "canary_changed" else "recovery"
        else:
            raise ValueError("Unknown event")

        self.latest[family] = max(at, self.latest.get(family, at))
        alert["families"] = sorted(name for name, last in self.latest.items()
                                   if now - self.window <= last <= now)
        if len(alert["families"]) >= 2:
            alert["decision"] = "ESCALATE"
        return alert


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate event field")
    return result


def correlate(feed, stream):
    invalid = False
    while line := stream.readline(4097):
        try:
            if len(line) > 4096:
                while line and not line.endswith(b"\n"):
                    line = stream.readline(4097)
                raise ValueError("Oversize event")
            alert = feed.accept(json.loads(line.decode("utf-8"), object_pairs_hook=_unique))
        except (ValueError, RecursionError):
            print("Rejected malformed, oversized or stale event.", file=sys.stderr)
            invalid = True
            continue
        if alert:
            print(json.dumps(alert), flush=True)
    return 2 if invalid else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("watch", help="Create and watch a new canary").add_argument("directory", type=Path)
    combine = modes.add_parser("correlate", help="Read projected events from stdin")
    combine.add_argument("--canary", help="Required for endpoint events. Exact absolute canary path")
    combine.add_argument("--window", type=int, default=60, help="Freshness in seconds (1 to 3600)")
    args = parser.parse_args()
    if args.command == "watch":
        return watch(args.directory)
    try:
        feed = Signals(args.canary, args.window)
    except ValueError as error:
        parser.error(str(error))
    return correlate(feed, sys.stdin.buffer)


if __name__ == "__main__":
    sys.exit(main())
