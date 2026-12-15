import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/defense-ledger/scripts"))
import mirror

sys.path.pop(0)

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
except ImportError:
    Ed25519PrivateKey = None


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "publication.txt"
        self.data = b"approved"
        self.source.write_bytes(self.data)
        self.dest = self.root / "copy"
        self.pin = hashlib.sha256(self.data).hexdigest()

    def create(self, **options):
        return mirror.Mirror(self.source, self.dest, self.pin, **options)

    def test_paired_inputs_and_missing_dependency(self):
        for options in ({"public_key": "a" * 64}, {"signature": b"a" * 64},
                        {"public_key": "x" * 64, "signature": b"a" * 64},
                        {"public_key": "a" * 64, "signature": b"a" * 63}):
            with self.assertRaises(ValueError):
                self.create(**options)
        with patch.dict(sys.modules, {"cryptography.hazmat.primitives.asymmetric.ed25519": None}):
            with self.assertRaisesRegex(ValueError, "cryptography"):
                self.create(public_key="a" * 64, signature=b"a" * 64)
        self.assertFalse(self.dest.exists())

    def test_changed_in_memory_baseline_is_not_written(self):
        copy = self.create()
        copy.data = b"other"
        with self.assertRaises(ValueError):
            copy.check()
        self.assertEqual(copy.target.read_bytes(), self.data)
        self.assertEqual(copy.repairs, 0)

    @unittest.skipIf(sys.platform == "win32", "POSIX modes")
    def test_permission_drift_stops_without_overwrite(self):
        copy = self.create()
        self.assertEqual(self.dest.stat().st_mode & 0o077, 0)
        self.assertEqual(copy.target.stat().st_mode & 0o077, 0)
        copy.target.chmod(0o644)
        with self.assertRaises(ValueError):
            copy.check()
        copy.target.chmod(0o600)
        copy.directory.chmod(0o755)
        with self.assertRaises(ValueError):
            copy.check()
        self.assertEqual(copy.repairs, 0)

    @unittest.skipUnless(Ed25519PrivateKey, "optional cryptography verification")
    def test_signature_pin_and_distinct_trust_anchor(self):
        signing_key = Ed25519PrivateKey.generate()
        public = signing_key.public_key().public_bytes_raw().hex()
        good = signing_key.sign(self.data)
        for bad in (signing_key.sign(b"wrong bytes"), Ed25519PrivateKey.generate().sign(self.data)):
            with self.assertRaisesRegex(ValueError, "signature"):
                self.create(public_key=public, signature=bad)
        self.assertFalse(self.dest.exists())
        self.source.write_bytes(b"wrong bytes")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.create(public_key=public, signature=signing_key.sign(b"wrong bytes"))
        self.source.write_bytes(self.data)
        copy = self.create(public_key=public, signature=good)
        self.source.write_bytes(b"untrusted later version")
        copy.target.write_bytes(b"damaged")
        self.assertTrue(copy.check())
        self.assertEqual(copy.target.read_bytes(), self.data)

    def test_cli_refusal_is_private(self):
        sig = self.root / "proof.sig"
        sig.write_bytes(b"bad signature")
        run = subprocess.run(
            [sys.executable, "-I", mirror.__file__, str(self.source), str(self.dest),
             "--sha256", self.pin, "--signature", str(sig), "--public-key", "a" * 64, "--json"],
            capture_output=True, text=True, timeout=5, check=False)
        self.assertEqual(run.returncode, 2)
        self.assertFalse(self.dest.exists())
        self.assertEqual(json.loads(run.stdout)["event"], "mirror_stopped")
        for value in (self.source.name, self.pin, str(sig), "a" * 64):
            self.assertNotIn(value, run.stdout + run.stderr)
