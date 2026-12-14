"""Independent entropy and softmax checks for the controlled meter."""

import hashlib
import json
import math
import shutil
import subprocess
import sys
import unittest
from decimal import localcontext
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from gnn_models.catalog import CatalogError
from gnn_models.controlled import ControlledReference, compare_actions, rational
from gnn_models.decision import decision


def energy(likelihood, r, logits):
    """Evaluate log normalizer minus expected preference minus mutual information."""
    states = (r, 1 - r)
    outcomes = [
        sum(a * b for a, b in zip(row, states, strict=True)) for row in likelihood
    ]
    log_z = math.log(sum(math.exp(d) for d in logits))
    return sum(
        float(row[s] * states[s]) * (log_z - d - math.log(row[s] / p))
        for row, p, d in zip(likelihood, outcomes, logits, strict=True)
        for s in (0, 1)
    )


class DecisionTests(unittest.TestCase):
    def run_report(self, *args):
        raw = subprocess.check_output(
            [sys.executable, "-m", "gnn_models", "controlled", "decision", *args]
        )
        return json.loads(raw)

    def test_controlled_forecasts_and_generalized_objective(self):
        report = self.run_report()
        ref = ControlledReference().verify()
        self.assertEqual(report["source_sha256"], ref["source_sha256"])
        self.assertEqual(report["record_sha256"], ref["record_sha256"])
        self.assertEqual(report["observation"], 0)
        self.assertEqual(report["posterior_state_0"], "2/3")
        self.assertEqual(report["preferred_action"], 1)
        self.assertEqual(report["forecast_tv"], "11/50")
        self.assertAlmostEqual(float(report["vfe"]), -math.log(9 / 40), places=13)
        weighted = 0
        for row, prior, share in zip(
            report["actions"], [F(11, 15), F(11, 30)], [2 / 3, 1 / 3], strict=True
        ):
            self.assertEqual(F(row["state_0"]), prior)
            expected = energy(rational(ref["A"]), prior, [0] * 3)
            self.assertAlmostEqual(float(row["efe"]), expected, places=13)
            self.assertAlmostEqual(
                float(row["future_at_prediction"]), expected, places=13
            )
            self.assertNotAlmostEqual(float(row["future_at_uniform"]), expected)
            weighted += share * expected
        kl = (2 * math.log(4 / 3) + math.log(2 / 3)) / 3
        self.assertAlmostEqual(
            float(report["gfe_at_prediction"]), -math.log(9 / 40) + kl + weighted
        )

    def test_sharp_span_is_shared_and_gauge_invariant(self):
        ref = ControlledReference().verify()
        A = rational(ref["A"])
        for value in ("0", "1/30", "1/4", "1"):
            report = self.run_report("--prior", value)
            controls = compare_actions(ref, F(value))
            p, q = map(F, controls["predicted_state_0"])
            shift = [float(v) for v in report["tie_logits"]]
            radius = float(report["tie_span"])
            self.assertGreater(radius, 0)
            self.assertAlmostEqual(max(shift) - min(shift), radius)

            def gap(d, p=p, q=q):
                return energy(A, p, d) - energy(A, q, d)

            base = gap([0, 0, 0])
            self.assertAlmostEqual(gap(shift), 0, places=13)
            self.assertAlmostEqual(gap([d + 17 for d in shift]), 0, places=13)
            self.assertLess(base * gap([v * 1.1 for v in shift]), 0)
            for corner in product([0, radius * 0.999], repeat=3):
                self.assertGreater(base * gap(corner), 0)

    def test_common_and_different_preferences_at_the_forecast_tie(self):
        report = self.run_report("--prior", "1/15")
        self.assertEqual(report["forecast_tv"], "0")
        self.assertEqual(report["decision_status"], "identical_forecasts")
        self.assertIsNone(report["tie_span"])
        self.assertIsNone(report["tie_logits"])
        self.assertIsNone(report["preferred_action"])
        A = rational(ControlledReference().verify()["A"])
        p, q = (F(a["state_0"]) for a in report["actions"])
        self.assertEqual(p, q)
        self.assertNotAlmostEqual(energy(A, p, [0, 0, 2]), energy(A, q, [0] * 3))

    def test_do_not_label_near_ties_as_identical(self):
        for sign in (-1, 1):
            prior = F(1, 15) + F(sign, 10**60)
            report = self.run_report("--prior", str(prior))
            self.assertGreater(F(report["forecast_tv"]), 0)
            self.assertEqual(report["decision_status"], "separated")
            self.assertEqual(report["preferred_action"], int(sign > 0))

    def test_non_neutral_record_is_rejected_even_after_rehashing(self):
        with TemporaryDirectory() as root:
            fixture = ControlledReference()
            fixture.data = shutil.copytree(fixture.data, Path(root) / "meter")
            record = fixture.data / "controlled_observation.record.json"
            content = json.loads(record.read_bytes())
            content["extraction"]["C_vector"] = [0, 1, 0]
            record.write_text(json.dumps(content))
            path = fixture.data / "reference.json"
            reference = json.loads(path.read_bytes())
            reference["record_sha256"] = (
                "sha256:" + hashlib.sha256(record.read_bytes()).hexdigest()
            )
            path.write_text(json.dumps(reference))
            with self.assertRaisesRegex(CatalogError, "neutral preference"):
                fixture.verify()

    def test_ambient_decimal_settings_cannot_change_the_receipt(self):
        data = ControlledReference().verify()
        expected = decision(data, F(1, 4))
        with localcontext() as context:
            context.prec = 4
            context.rounding = "ROUND_DOWN"
            self.assertEqual(decision(data, F(1, 4)), expected)

    def test_invalid_priors(self):
        for value in ("-1/15", "12/11", "1/0", "NaN"):
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "gnn_models",
                    "controlled",
                    "decision",
                    "--prior",
                    value,
                ],
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, b"")
            self.assertNotIn(b"Traceback", proc.stderr)
