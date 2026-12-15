import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACK = [sys.executable, "-I", str(ROOT / "tools/package.py")]


class PackageTests(unittest.TestCase):
    def test_rebuild_and_run_extracted_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "skill.zip"
            digest = subprocess.check_output([*PACK, "--write", str(path)])
            self.assertEqual(digest, subprocess.check_output([*PACK, "--verify", str(path)]))
            with ZipFile(path) as archive:
                self.assertIsNone(archive.testzip())
                skill = ROOT / "skills/defense-ledger"
                expected = {"defense-ledger/LICENSE"} | {
                    p.relative_to(skill.parent).as_posix() for p in skill.rglob("*")
                    if p.is_file() and p.suffix in (".py", ".yaml", ".md", ".jpg")
                }
                self.assertEqual(set(archive.namelist()), expected)
                icon = "assets/rabbit.jpg"
                metadata = archive.read("defense-ledger/agents/openai.yaml").decode()
                for field in ("icon_small", "icon_large"):
                    self.assertIn(f'{field}: "./{icon}"', metadata)
                self.assertEqual(archive.read("defense-ledger/" + icon), (skill / icon).read_bytes())
                archive.extractall(tmp)
            result = subprocess.check_output(
                [sys.executable, "-I", "scripts/selfcheck.py", "--json"],
                cwd=Path(tmp) / "defense-ledger", timeout=20)
            self.assertEqual(json.loads(result), {
                "synthetic": True, "shared": [200, 200, 429], "repairs": 1,
                "decoy": [404, 200, 429], "correlated": "ESCALATE",
                "recovery": [200, 429, 503, 503, 200], "would_block": 1,
            })

    def test_refuses_mismatch_and_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "other.zip"
            path.write_bytes(b"foreign")
            for mode in ("--verify", "--write"):
                result = subprocess.run([*PACK, mode, str(path)], capture_output=True, timeout=10)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(path.read_bytes(), b"foreign")
