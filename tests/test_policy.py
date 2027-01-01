"""Check selection with complete joint paths independently of the sequential computation."""

import json
import subprocess
import sys
import unittest
from fractions import Fraction as F
from itertools import product

from gnn_models.controlled import ControlledReference, rational
from gnn_models.policy import policy_report


class PolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = ControlledReference().verify()

    def command(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "gnn_models", "controlled", *args],
            capture_output=True, text=True,
        )

    def test_example(self):
        result = self.command("policy")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["record_sha256"], self.ref["record_sha256"])
        self.assertEqual(report["source_sha256"], self.ref["source_sha256"])
        self.assertEqual(report["action_zero_given_state"], ["3/4", "1/4"])
        first, second = report["actions"]
        self.assertEqual(first["selection_probability"], "7/12")
        self.assertEqual(second["selection_probability"], "5/12")
        self.assertEqual(first["set"]["state_0_by_reading"][2], "11/39")
        self.assertEqual(first["observed"]["state_0_by_reading"][2], "29/71")
        self.assertEqual(first["observed"]["initial_state_0"], "6/7")
        self.assertEqual(first["observed"]["predicted_state_0"], "29/35")

    def test_order_reverses_with_strict_overlap(self):
        rows = policy_report(self.ref, F(1, 17), (F(3, 4), F(1, 4)))["actions"]
        for mode, gap in [("set", F(-3, 110)), ("observed", F(31, 1530))]:
            left, right = (r[mode] for r in rows)
            self.assertEqual(F(left["predicted_state_0"]) - F(right["predicted_state_0"]), gap)
            for y in range(3):
                delta = F(left["state_0_by_reading"][y]) - F(right["state_0_by_reading"][y])
                self.assertGreater(delta * gap, 0)

    def test_entire_reversal_window(self):
        # Keep the independent closed forms separate from the sequential update.
        lo, hi, eps = F(1, 19), F(1, 15), F(1, 10**12)
        priors = {F(i, 120) for i in range(121)} | {F(1, 17)}
        priors.update(p + d for p in (lo, hi) for d in (-eps, 0, eps))
        for p in sorted(priors):
            with self.subTest(prior=p):
                rows = policy_report(self.ref, p, (F(3, 4), F(1, 4)))["actions"]
                fixed = 3 * (15*p - 1) / (10 * (1 + 5*p))
                chosen = (19*p - 1) * (11*p + 3) / (10 * (1 + 17*p) * (1 + p))
                self.assertEqual(fixed == 0, p == hi)
                self.assertEqual(chosen == 0, p == lo)
                self.assertEqual(fixed * chosen < 0, lo < p < hi)
                for route, gap in (("set", fixed), ("observed", chosen)):
                    left, right = (row[route] for row in rows)
                    self.assertEqual(
                        F(left["predicted_state_0"]) - F(right["predicted_state_0"]), gap
                    )
                    for y in range(3):
                        delta = F(left["state_0_by_reading"][y]) - F(right["state_0_by_reading"][y])
                        self.assertEqual(delta == 0, gap == 0)
                        self.assertEqual(delta > 0, gap > 0)

    def test_complete_path_sums(self):
        A, B = (rational(self.ref[k]) for k in ("A", "B"))
        grid = [F(0), F(1, 15), F(1, 4), F(1, 2), F(1)]
        for prior, left, right in product(grid, repeat=3):
            report = policy_report(self.ref, prior, (left, right))
            prior_mass = [prior, 1 - prior]
            first = [p * h for p, h in zip(prior_mass, A[0], strict=True)]
            weighted = F(0)
            for row in report["actions"]:
                a = row["action"]
                propensity = (left, right) if a == 0 else (1 - left, 1 - right)
                for mode, weights in [("set", (1, 1)), ("observed", propensity)]:
                    mass = sum(p * q for p, q in zip(first, weights, strict=True))
                    if mode == "observed":
                        self.assertEqual(F(row["selection_probability"]), mass / sum(first))
                    if not mass:
                        self.assertIsNone(row[mode])
                        continue
                    dist = row[mode]
                    if mode == "observed":
                        weighted += F(row["selection_probability"]) * F(dist["initial_state_0"])
                    for y in range(3):
                        joint = [
                            sum(first[i] * weights[i] * B[j][i][a] * A[y][j] for i in range(2))
                            for j in range(2)
                        ]
                        self.assertEqual(F(dist["reading_mass"][y]), sum(joint) / mass)
                        self.assertEqual(F(dist["state_0_by_reading"][y]), joint[0] / sum(joint))
                    if left == right and mode == "observed":
                        self.assertEqual(row["set"], dist)
            self.assertEqual(weighted, first[0] / sum(first))

    def test_no_action_support(self):
        report = json.loads(self.command("policy", "--action-zero", "0", "0").stdout)
        first, second = report["actions"]
        self.assertIsNone(first["observed"])
        self.assertEqual(first["selection_probability"], "0")
        self.assertIsNotNone(first["set"])
        self.assertEqual(second["set"], second["observed"])

    def test_invalid_inputs(self):
        for pair in [(F(0), True), (F(1),), (F(-1), F(1)), (F(0), F(2))]:
            with self.assertRaises(ValueError):
                policy_report(self.ref, F(1, 4), pair)
        for args in [
            ("decision", "--action-zero", "1", "1"),
            ("policy", "--action-zero", "1", "2"),
            ("policy", "--action-zero", "0/0", "1"),
            ("policy", "--prior", "3/2"),
        ]:
            result = self.command(*args)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
