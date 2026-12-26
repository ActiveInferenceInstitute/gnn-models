"""Regression checks for bounded rational arguments in the controlled CLI."""

import json
import subprocess
import sys
import unittest

COMMAND = (sys.executable, "-m", "gnn_models", "controlled")


def run_cli(*args):
    return subprocess.run([*COMMAND, *args], capture_output=True, check=False)


class BoundedRationalCliTests(unittest.TestCase):
    def report(self, *args):
        result = run_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        return json.loads(result.stdout)

    def test_exponent_limit_applies_to_every_rational_option(self):
        cases = {
            "defer-cost": (("reports", "--defer-cost", "{value}"),),
            "action-zero": (
                ("policy", "--action-zero", "{value}", "1/2"),
                ("policy", "--action-zero", "1/2", "{value}"),
            ),
            "weight": (("mixture", "--weight", "{value}"),),
            "span": (("mixture", "--span", "{value}"),),
        }
        for option, templates in cases.items():
            for value in ("1e10001", "1e-10002"):
                for template in templates:
                    args = tuple(part.format(value=value) for part in template)
                    with self.subTest(option=option, args=args):
                        result = run_cli(*args)
                        self.assertEqual(result.returncode, 1)
                        self.assertEqual(result.stdout, b"")
                        self.assertIn(b"Decimal exponent would add more than", result.stderr)
                        self.assertIn(b"10000", result.stderr)
                        self.assertNotIn(b"Traceback", result.stderr)
                        self.assertEqual(result.stderr.count(b"\n"), 1)

    def test_valid_rational_syntax_preserves_reports(self):
        default_reports = self.report("reports")
        self.assertEqual(self.report("reports", "--defer-cost", "0.25"), default_reports)
        self.assertEqual(self.report("reports", "--defer-cost", "2.5e-1"), default_reports)
        self.assertEqual(
            self.report("reports", "--defer-cost", "1"),
            self.report("reports", "--defer-cost", "1/1"),
        )

        default_policy = self.report("policy")
        self.assertEqual(
            self.report("policy", "--action-zero", "0.75", "0.25"), default_policy
        )
        self.assertEqual(
            self.report("policy", "--action-zero", "7.5e-1", "2.5e-1"), default_policy
        )
        self.assertEqual(
            self.report("policy", "--action-zero", "0.5", "1/4"),
            self.report("policy", "--action-zero", "1/2", "0.25"),
        )

        default_mixture = self.report("mixture")
        self.assertEqual(self.report("mixture", "--weight", "0.5"), default_mixture)
        self.assertEqual(self.report("mixture", "--span", "1.0"), default_mixture)
        self.assertEqual(
            self.report("mixture", "--weight", "8e-1", "--span", "1e-1"),
            self.report("mixture", "--weight", "4/5", "--span", "1/10"),
        )
        self.assertEqual(
            self.report("mixture", "--span", "0"),
            self.report("mixture", "--span", "0e10001"),
        )


if __name__ == "__main__":
    unittest.main()
