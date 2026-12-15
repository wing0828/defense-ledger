"""Create a dedicated publication copy and repair it from pinned, in-memory bytes."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep, time

MAX_BYTES = 8 * 1024 * 1024


def require_private(info):
    """Refuse redirects and POSIX ownership/mode drift on managed objects."""
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Reparse point refused")
    if os.name == "posix" and (info.st_uid != os.geteuid() or info.st_mode & 0o077):
        raise ValueError("Managed object must be private to its owner")


def inspect(path, *, private=False, limit=MAX_BYTES):
    info = path.lstat()
    if private:
        require_private(info)
    elif getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Reparse point refused")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Only single-link regular files are supported")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as source:
        opened = os.fstat(source.fileno())
        if not os.path.samestat(info, opened) or opened.st_nlink != 1:
            raise ValueError("File identity changed before read")
        return source.read(limit + 1)


def verify_signature(data, public_key, signature):
    """Verify a detached signature over exactly the bytes pinned by the operator."""
    if (not isinstance(public_key, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", public_key)
            or not isinstance(signature, bytes) or len(signature) != 64):
        raise ValueError("Supply a 64-hex Ed25519 public key and 64-byte signature together")
    try:
        from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError:
        raise ValueError("Signed mode requires the cryptography package") from None
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key)).verify(signature, data)
    except (InvalidSignature, UnsupportedAlgorithm, ValueError):
        raise ValueError("Ed25519 signature verification failed") from None


class Mirror:
    """Manage one disposable, non-secret copy in a newly created private directory."""

    def __init__(self, source, directory, expected, *, public_key=None, signature=None):
        self.data = inspect(source)
        self._digest = expected.lower()
        valid_size = 0 < len(self.data) <= MAX_BYTES
        if not valid_size or hashlib.sha256(self.data).hexdigest() != self._digest:
            raise ValueError("Invalid size or SHA-256 mismatch")
        if public_key is not None or signature is not None:
            verify_signature(self.data, public_key, signature)
        directory.mkdir(mode=0o700)
        self.directory = directory
        self.identity = directory.stat()
        self.target = directory / source.name
        self.repairs = 0
        self._publish()

    def _check_directory(self):
        info = self.directory.lstat()
        require_private(info)
        if not stat.S_ISDIR(info.st_mode) or not os.path.samestat(info, self.identity):
            raise ValueError("Managed directory changed")

    def _publish(self):
        self._check_directory()
        if hashlib.sha256(self.data).hexdigest() != self._digest:
            raise ValueError("Recovery baseline changed")
        temp = None
        try:
            with NamedTemporaryFile(dir=self.directory, delete=False) as stream:
                temp = Path(stream.name)
                stream.write(self.data)
                stream.flush()
                os.fsync(stream.fileno())
            self._check_directory()
            os.replace(temp, self.target)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
        if inspect(self.target, private=True) != self.data:
            raise ValueError("Publication verification failed")

    def check(self):
        self._check_directory()
        try:
            current = inspect(self.target, private=True)
        except FileNotFoundError:
            current = None
        if current == self.data:
            return False
        if self.repairs >= 3:
            raise ValueError("Repair budget exhausted. Isolate and investigate")
        self._publish()
        self.repairs += 1
        return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("directory", type=Path, help="New directory in a trusted local parent")
    parser.add_argument("--sha256", required=True, help="Independently trusted source digest")
    parser.add_argument("--public-key", help="Trusted Ed25519 public key as 64 hex characters")
    parser.add_argument("--signature", type=Path, help="Detached 64-byte Ed25519 signature")
    parser.add_argument("--json", action="store_true", help="Emit path-free JSON lines on stdout")
    args = parser.parse_args()

    def notify(event, message):
        if args.json:
            print(json.dumps({"event": event, "at": int(time())}), flush=True)
        else:
            print(message, flush=True)

    try:
        signature = inspect(args.signature, limit=64) if args.signature is not None else None
        mirror = Mirror(args.source, args.directory, args.sha256,
                        public_key=args.public_key, signature=signature)
        notify("mirror_ready", "READY: watching disposable copy only")
        while True:
            sleep(1)
            if mirror.check():
                notify("mirror_restored", f"RESTORED: {mirror.repairs}/3. Investigate change.")
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as error:
        if args.json:
            notify("mirror_stopped", "")
        print("STOPPED:", error if isinstance(error, ValueError) else type(error).__name__,
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
