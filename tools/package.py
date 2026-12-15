"""Rebuild or verify the skill ZIP from the reviewed checkout. No Git or network required."""
import argparse
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "defense-ledger"
FILES = (
    "LICENSE", "SKILL.md", "agents/openai.yaml", "assets/rabbit.jpg",
    "references/contract.md", "references/controls.md", "references/drill.md",
    "references/incident.md", "references/protection.md", "references/signals.md",
    "scripts/assess.py", "scripts/drill.py", "scripts/guard.py",
    "scripts/mirror.py", "scripts/selfcheck.py", "scripts/signals.py",
)


def build():
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name in FILES:
            path = (ROOT if name == "LICENSE" else SKILL) / name
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Expected a regular file: {name}")
            entry = ZipInfo(f"defense-ledger/{name}", (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            # ZIP_STORED keeps the result independent of the zlib version.
            data = path.read_bytes()
            if path.suffix != ".jpg":
                data = data.replace(b"\r\n", b"\n")
            archive.writestr(entry, data)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", type=Path, help="Create a new archive without overwriting")
    mode.add_argument("--verify", type=Path, help="Compare an existing ZIP byte for byte")
    args = parser.parse_args()
    data = build()
    if args.verify and args.verify.read_bytes() != data:
        parser.exit(1, "Archive differs from checkout\n")
    if args.write:
        with args.write.open("xb") as stream:
            stream.write(data)
    print(hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
