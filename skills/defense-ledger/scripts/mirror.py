"""Create a dedicated publication copy and repair it from pinned, in-memory bytes."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys
from tempfile import NamedTemporaryFile
from time import sleep

MAX_BYTES = 8 * 1024 * 1024


def inspect(path):
    info = path.lstat()
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Reparse point refused")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Only single-link regular files are supported")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as source:
        opened = os.fstat(source.fileno())
        if not os.path.samestat(info, opened) or opened.st_nlink != 1:
            raise ValueError("File identity changed before read")
        return source.read(MAX_BYTES + 1)


class Mirror:
    """Manage one disposable, non-secret copy in a newly created private directory."""

    def __init__(self, source, directory, expected):
        self.data = inspect(source)
        valid_size = 0 < len(self.data) <= MAX_BYTES
        if not valid_size or hashlib.sha256(self.data).hexdigest() != expected.lower():
            raise ValueError("Invalid size or SHA-256 mismatch")
        directory.mkdir(mode=0o700)
        self.directory = directory
        self.identity = directory.stat()
        self.target = directory / source.name
        self.repairs = 0
        self._publish()

    def _check_directory(self):
        info = self.directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or not os.path.samestat(info, self.identity):
            raise ValueError("Managed directory changed")

    def _publish(self):
        self._check_directory()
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
        if inspect(self.target) != self.data:
            raise ValueError("Publication verification failed")

    def check(self):
        self._check_directory()
        try:
            current = inspect(self.target)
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
    args = parser.parse_args()
    try:
        mirror = Mirror(args.source, args.directory, args.sha256)
        print("READY: watching disposable copy only", flush=True)
        while True:
            sleep(1)
            if mirror.check():
                print(f"RESTORED: {mirror.repairs}/3. Investigate change.", flush=True)
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as error:
        print("STOPPED:", error if isinstance(error, ValueError) else type(error).__name__,
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
