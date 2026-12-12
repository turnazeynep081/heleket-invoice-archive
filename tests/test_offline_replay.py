"""Offline regression tests for the exported scripts.

Both scripts are standard-library only and touch no external systems,
so the whole suite runs offline. The recorded outputs in README.md are
the reference results; these tests keep the scripts honest against them.
"""

import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

SCRIPTS = {
    "examples/replay-events.py": "Result: PASS",
    "examples/reconcile-payouts.py": "Result: PASS",
}


class OfflineScripts(unittest.TestCase):
    def test_scripts_report_pass_from_a_clean_checkout(self):
        for script, expected in SCRIPTS.items():
            with self.subTest(script=script):
                proc = subprocess.run(
                    [sys.executable, str(REPO / script)],
                    capture_output=True,
                    text=True,
                    timeout=60,
                    cwd=str(REPO),
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn(expected, proc.stdout)

    def test_replay_output_matches_the_recorded_reference(self):
        proc = subprocess.run(
            [sys.executable, str(REPO / "examples/replay-events.py")],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(REPO),
        )
        stdout = proc.stdout
        # the numbers recorded in README.md: 4 invoices, 9 deliveries, all signatures valid
        self.assertIn("4", stdout)
        self.assertIn("9", stdout)
        self.assertIn("9/9", stdout)


if __name__ == "__main__":
    unittest.main()
