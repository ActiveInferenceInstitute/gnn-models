"""Boundary checks for two controlled trajectories and prior sensitivity."""
import json
import shutil
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from gnn_models.catalog import CatalogError
from gnn_models.controlled import ControlledReference, enumerate_filter, rational


class SensitivityTests(unittest.TestCase):
    def test_controlled_verification_requires_both_distinct_declared_paths(self):
        original = ControlledReference()
        left, right = original.verify()["cases"]
        for cases in ([], [left], [left, left], [right, left, right],
                      [left, dict(right, actions=[True])],
                      [left, dict(right, actions=[-1])],
                      [left, dict(right, actions=[2])],
                      [left, dict(right, observations=[False, 2])],
                      [left, dict(right, observations=[0, -1])]):
            with self.subTest(cases=cases), TemporaryDirectory() as tmp:
                copy = ControlledReference()
                copy.data = shutil.copytree(original.data, Path(tmp) / "controlled")
                path = copy.data / "reference.json"
                data = json.loads(path.read_bytes())
                path.write_text(json.dumps(dict(data, cases=cases)))
                with self.assertRaises(CatalogError):
                    copy.verify()

    def test_all_second_observations_preserve_the_crossing(self):
        from gnn_models.controlled import compare_actions

        ref = ControlledReference().verify()
        A, B = rational(ref["A"]), rational(ref["B"])
        for i in range(121):
            p = Fraction(i, 120)
            comparison = compare_actions(ref, p)
            self.assertEqual(comparison["tie_prior"], "1/15")
            for k, row in enumerate(comparison["outcomes"]):
                enumerated = [Fraction(enumerate_filter([p, 1 - p], A, B, [0, k], a)[1][1])
                              for a in (0, 1)]
                self.assertEqual(row["observation"], k)
                self.assertEqual(row["state_1"], list(map(str, enumerated)))
                gap = enumerated[1] - enumerated[0]
                self.assertEqual(row["difference"], str(gap))
                self.assertEqual((gap > 0) - (gap < 0), (i > 8) - (i < 8))

    def test_installed_interface(self):
        cmd = [sys.executable, "-m", "gnn_models", "controlled", "compare"]
        result = json.loads(subprocess.check_output(cmd))
        self.assertEqual(result["prior_state_0"], "1/4")
        self.assertEqual(result["outcomes"][2]["difference"], "385/1872")
        tied = json.loads(subprocess.check_output([*cmd, "--prior", "1/15"]))
        self.assertEqual([row["difference"] for row in tied["outcomes"]], ["0"] * 3)
        self.assertEqual(result["actions"], [0, 1])
        self.assertEqual(result["first_state_0"], "2/3")
        self.assertEqual(result["predicted_state_0"], ["11/15", "11/30"])
        for value in ("-1/10", "2", "1/0", "NaN"):
            run = subprocess.run([*cmd, "--prior", value], check=False, capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(run.stdout, b"")
            self.assertNotIn(b"Traceback", run.stderr)

    def test_contrast_slopes_at_the_shared_tie(self):
        ref = ControlledReference().verify()
        A, B = rational(ref["A"]), rational(ref["B"])
        p = Fraction(1, 15)
        for (u, v), expected in zip(A, ("36/25", "900/289", "4725/2738"), strict=True):
            # For each starting state, sum paths to each terminal state.
            # N and Z are affine in p, so (N/Z)' has constant numerator.
            rates = []
            for a in (0, 1):
                n = [A[0][j] * B[1][j][a] * v for j in (0, 1)]
                z = [n[j] + A[0][j] * B[0][j][a] * u for j in (0, 1)]
                evidence = p * z[0] + (1 - p) * z[1]
                rates.append((n[0] * z[1] - n[1] * z[0]) / evidence**2)
            slope = Fraction(27, 8) * u * v / ((11 * u + 9 * v) / 20)**2
            self.assertEqual(rates[1] - rates[0], slope)
            self.assertEqual(str(slope), expected)
