import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/defense-ledger/scripts/drill.py"
KEYS = {"identity": "BCA", "ransomware": "ABC", "supply-chain": "CAB",
        "agent": "BAC", "false-alarm": "ACB"}


def run(*args, stdin=""):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], input=stdin,
                          capture_output=True, encoding="utf-8", timeout=10)


class Drill(unittest.TestCase):
    def test_every_case_and_language(self):
        for case, key in KEYS.items():
            for language in ("ko", "en"):
                with self.subTest(case=case, language=language):
                    result = run(case, "--lang", language, "--answers", key)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("3/3 " + ("복기" if language == "ko" else "DEBRIEF"), result.stdout)
                    self.assertEqual(result.stdout.count("→"), 3)

    def test_no_early_solution_or_future_round(self):
        for case, key in KEYS.items():
            for index in range(3):
                args = [case, "--answers"]
                if index:
                    args.append(key[:index])
                result = run(*args)
                self.assertEqual(result.returncode, 0)
                lines = result.stdout.splitlines()
                self.assertEqual(len(lines), 5)
                self.assertTrue(lines[1].startswith(f"{index + 1}/3 "))
                self.assertEqual([line[0] for line in lines[2:]], list("ABC"))
                self.assertNotIn("→", result.stdout)

    def test_critical_miss_overrides_high_score(self):
        for case, answers in {"identity": "ACA", "ransomware": "CBC", "supply-chain": "AAB",
                              "agent": "CAC", "false-alarm": "CCB"}.items():
            result = run(case, "--answers", answers)
            self.assertIn("2/3 RETRAIN", result.stdout)
            self.assertIn("Critical misses 1", result.stdout)

    def test_noncritical_miss(self):
        result = run("identity", "--answers", "bcc")
        self.assertIn("2/3 DEBRIEF", result.stdout)

    def test_interactive_retries_and_matches_replay(self):
        result = run("agent", "--lang", "ko", stdin="AB\nb\na\nc\n")
        replay = run("agent", "--lang", "ko", "--answers", "BAC")
        self.assertEqual(result.returncode, 0)
        self.assertTrue(result.stdout.endswith(replay.stdout))
        self.assertEqual(result.stdout.count("1/3 "), 2)

    def test_quit_and_eof_do_not_score(self):
        for data in ("", "A\nQ\n"):
            result = run("identity", stdin=data)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn("→", result.stdout)

    def test_invalid_replay(self):
        for args in (("invalid",), ("identity", "--answers", "ABCD"),
                     ("agent", "--answers", "A;B"), ("agent", "--lang", "other")):
            result = run(*args)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
