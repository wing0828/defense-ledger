import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/defense-ledger/scripts/assess.py"
KEYS = "ownership inventory access secrets baseline build telemetry alerting response change backups restore".split()


def row(n=1, control="access", result="met", date="2026-03-08"):
    return dict(control=control, ref=f"E{n:04}", date=date, result=result)


def packet(*rows, incident="none-reported"):
    return dict(scope="S0001", incident=incident, records=rows)


def complete():
    return packet(*(row(i, key) for i, key in enumerate(KEYS)))


def run(data, days="30", cutoff="2026-03-08"):
    raw = data if isinstance(data, bytes) else json.dumps(data).encode()
    return subprocess.run([sys.executable, "-I", str(SCRIPT), "--days", days,
                           "--as-of", cutoff], input=raw, capture_output=True, timeout=10)


class Assessment(unittest.TestCase):
    def report(self, data, decision):
        proc = run(data)
        self.assertEqual(proc.returncode, {"READY_FOR_REVIEW": 0, "REVIEW": 1,
                                          "HOLD": 3, "ESCALATE": 4}[decision], proc.stderr)
        self.assertFalse(proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["decision"], decision)
        self.assertEqual(sum(result["counts"].values()), 12)
        self.assertEqual([r["control"] for r in result["controls"]], KEYS)
        return result

    def invalid(self, data, **kwargs):
        proc = run(data, **kwargs)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertFalse(proc.stdout)
        self.assertNotIn(b"PRIVATE_MARKER", proc.stderr)
        self.assertNotIn(b"Traceback", proc.stderr)

    def test_full_review(self):
        self.assertEqual(self.report(complete(), "READY_FOR_REVIEW")["counts"], {"supported": 12})

    def test_unknown_incident(self):
        self.report(dict(complete(), incident="unknown"), "REVIEW")

    def test_active_overrides_gap_or_complete(self):
        for status in ("suspected", "confirmed"):
            self.report(packet(row(result="gap"), incident=status), "ESCALATE")
            self.report(dict(complete(), incident=status), "ESCALATE")

    def test_no_evidence(self):
        self.assertEqual(self.report(packet(), "REVIEW")["counts"], {"missing": 12})

    def test_exact_age(self):
        report = self.report(packet(row(date="2026-02-06"),
                                    row(2, "restore", date="2026-02-05")), "REVIEW")
        self.assertEqual(report["counts"], {"supported": 1, "stale": 1, "missing": 10})
        self.assertEqual(report["controls"][-1]["stale_refs"], ["E0002"])

    def test_expired_gap_cannot_disappear(self):
        old = row(result="gap", date="2024-02-29")
        self.assertEqual(self.report(packet(old), "HOLD")["counts"]["gap"], 1)
        self.assertEqual(self.report(packet(old, row(2)), "HOLD")["counts"]["conflict"], 1)

    def test_current_uncertainty(self):
        result = self.report(packet(row(), row(2, result="inconclusive")), "REVIEW")
        self.assertEqual(result["counts"]["inconclusive"], 1)

    def test_old_positive_does_not_cancel_gap(self):
        result = self.report(packet(row(date="2023-01-01"), row(2, result="gap")), "HOLD")
        self.assertEqual(result["counts"]["gap"], 1)

    def test_example_and_order(self):
        data = json.loads((ROOT / "examples/release.json").read_bytes())
        result = self.report(data, "HOLD")
        self.assertEqual(result["counts"], dict(gap=1, conflict=1, supported=1, stale=1,
                                                missing=7, inconclusive=1))
        data["records"].reverse()
        self.assertEqual(result, self.report(data, "HOLD"))

    def test_bom_and_size_limit(self):
        raw = b"\xef\xbb\xbf" + json.dumps(packet()).encode()
        self.report(raw.ljust(65536), "REVIEW")
        self.invalid(raw.ljust(65537))

    def test_malformed_json(self):
        for raw in (b"", b"\xff", b"[" * 3000, b'{"scope":"S0001","scope":"S0002",'
                    b'"incident":"unknown","records":[]}', b"9" * 20000):
            self.invalid(raw)

    def test_duplicate_nested_key(self):
        raw = json.dumps(packet(row())).replace('"met"', '"gap","result":"met"')
        self.invalid(raw.encode())

    def test_invalid_record(self):
        for bad in (None, [], {}, dict(row(), ref="PRIVATE_MARKER"), dict(row(), ref="E０００１"),
                    dict(row(), ref="E0001\n"), dict(row(), note="PRIVATE_MARKER"),
                    row(control=[]), row(control="custom"), row(result="pass"),
                    row(date="2026-03-09"), row(date="2026-02-29"), row(date="20260301")):
            self.invalid(packet(bad))

    def test_invalid_envelope(self):
        for data in (None, [], {}, packet(row(), row()), packet(incident="ok"),
                     dict(packet(), scope="PRIVATE_MARKER"), dict(packet(), records={}),
                     dict(packet(), extra="PRIVATE_MARKER"), packet(*(row(i) for i in range(257)))):
            self.invalid(data)

    def test_policy_bounds(self):
        for days in ("0", "-1", "366", "x"):
            self.invalid(packet(), days=days)
        self.invalid(packet(), cutoff="20260203")


if __name__ == "__main__":
    unittest.main()
