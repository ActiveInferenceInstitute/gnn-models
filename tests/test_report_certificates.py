"""Ensure the optional proof input covers the entire controlled-meter comparison."""

import subprocess
import sys
import unittest
from pathlib import Path


class CertificateTests(unittest.TestCase):
    def test_coq_inputs(self):
        root = Path(__file__).resolve().parents[1]
        proof = (root / "proofs" / "FiniteReports.v").read_text(encoding="utf-8")
        generated = subprocess.check_output(
            [sys.executable, root / "scripts" / "check_reports.py"], text=True
        )
        self.assertTrue(generated.startswith(proof))
        self.assertEqual(generated.count("Example report_"), 10)
        for control in (0, 1):
            self.assertIn(f"Example entries_{control} :", generated)
            for code in ("012", "001", "010", "011", "000"):
                self.assertIn(f"Example report_{control}_{code} :", generated)
        self.assertIn("= (174, 174).", generated)
        self.assertIn("= (191, 200).", generated)
