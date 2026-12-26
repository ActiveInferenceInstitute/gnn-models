"""Independent entropy and softmax checks for the controlled meter."""

import hashlib
import json
import math
import shutil
import subprocess
import sys
import unittest
from decimal import MIN_EMIN, Decimal, localcontext
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from gnn_models.catalog import CatalogError
from gnn_models.controlled import ControlledReference, compare_actions, rational
from gnn_models.decision import decision, preference_report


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
    def run_report(self, *args, asset="decision"):
        raw = subprocess.check_output(
            [sys.executable, "-m", "gnn_models", "controlled", asset, *args]
        )
        return json.loads(raw)

    def test_cli_uniform_preferences_reproduce_neutral_decision(self):
        for prior_args in ((), ("--prior", "1/15")):
            with self.subTest(prior_args=prior_args):
                neutral = self.run_report(*prior_args)
                weights = self.run_report(*prior_args, "--weights", "2", "2", "2", asset="preference")
                logits = self.run_report(*prior_args, "--logits", "-1/2", "-.5", "-5e-1", asset="preference")
                self.assertEqual(weights, logits)
                self.assertEqual(weights["schema"], "gnn-controlled-preference-comparison/v1")
                self.assertEqual(weights["outcome_preferences"], ["1/3"] * 3)
                for field in (
                    "units", "prior_state_0", "source_sha256", "record_sha256",
                    "reader_revision", "gap_0_minus_1", "preferred_action", "decision_status",
                ):
                    self.assertEqual(weights[field], neutral[field])
                self.assertEqual(
                    [row["efe"] for row in weights["actions"]],
                    [row["efe"] for row in neutral["actions"]],
                )

    def test_cli_shared_logits_cross_the_predicted_reversal(self):
        neutral = self.run_report()
        for logit, preferred in (("1/10", 1), ("3/20", 0)):
            with self.subTest(logit=logit):
                report = self.run_report("--logits", logit, logit, "0", asset="preference")
                self.assertEqual(report["preferred_action"], preferred)
                expected = F(neutral["gap_0_minus_1"]) - F(logit) * F(neutral["forecast_tv"])
                self.assertLess(abs(F(report["gap_0_minus_1"]) - expected), F(1, 10**55))

    def test_cli_nonuniform_weights_are_normalized_exactly(self):
        report = self.run_report("--weights", "1.2", "6/5", "1e0", asset="preference")
        self.assertEqual(report["outcome_preferences"], ["6/17", "6/17", "5/17"])
        self.assertEqual(report["preferred_action"], 0)

    def test_cli_exponent_admission_limit_is_not_a_support_error(self):
        # Small enough to expand safely if the admission check regresses.
        for value in ("1e10001", "1e-10002"):
            for args in (
                ("--weights", "1", "1", value),
                ("--logits", "0", "0", "-" + value),
                ("--weights", "1", "1", "1", "--prior", value),
            ):
                with self.subTest(args=args):
                    proc = subprocess.run(
                        [sys.executable, "-m", "gnn_models", "controlled", "preference", *args],
                        capture_output=True,
                        check=False,
                    )
                    self.assertEqual((proc.returncode, proc.stdout), (1, b""))
                    self.assertIn(b"Decimal exponent would add more than", proc.stderr)
                    self.assertNotIn(b"Traceback", proc.stderr)

    def test_cli_zero_significands_do_not_expand_exponents(self):
        report = self.run_report(
            "--logits", "-0e10001", "0e-10002", "0",
            "--prior", "0e10001", asset="preference",
        )
        self.assertEqual(
            report,
            self.run_report("--weights", "1", "1", "1", "--prior", "0", asset="preference"),
        )

    def test_cli_compact_logits_preserve_a_shift_at_the_admission_limit(self):
        report = self.run_report("--logits", "0", "0", "1", asset="preference")
        self.assertEqual(
            report,
            self.run_report(
                "--logits", "1e10000", "1e10000", "1" + "0" * 9999 + "1", asset="preference",
            ),
        )

    def test_cli_large_compact_and_explicit_priors_are_exact(self):
        prior = "1/1" + "0" * 4300
        report = self.run_report("--weights", "1", "1", "1", "--prior", "1e-4300", asset="preference")
        self.assertEqual(report["prior_state_0"], prior)
        self.assertEqual(
            report,
            self.run_report("--weights", "1", "1", "1", "--prior", prior, asset="preference"),
        )

    def test_cli_huge_compact_prior_works_across_controlled_commands(self):
        prior = "1/1" + "0" * 4300
        for asset in ("decision", "compare", "policy", "mixture", "reports"):
            with self.subTest(asset=asset):
                proc = subprocess.run(
                    [sys.executable, "-m", "gnn_models", "controlled", asset, "--prior", "1e-4300"],
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr.decode())
                self.assertNotIn(b"Traceback", proc.stderr)
                self.assertEqual(json.loads(proc.stdout)["prior_state_0"], prior)

    def test_cli_logit_shift_preserves_the_entire_report(self):
        logits = (F(1, 10), F(1, 7), F(-1, 2))
        report = self.run_report("--logits", *map(str, logits), "--prior", "1/3", asset="preference")
        shifted = tuple(str(t - 10**25) for t in logits)
        self.assertEqual(
            report,
            self.run_report("--prior", "1/3", "--logits", *shifted, asset="preference"),
        )
        self.assertEqual(report["prior_state_0"], "1/3")
        self.assertEqual(report["units"], "nats")

    def test_cli_rejects_invalid_support_and_preference_option_usage(self):
        weights = ("--weights", "1", "1", "1")
        logits = ("--logits", "0", "0", "0")
        cases = (
            (("preference",), 2, b"requires exactly one"),
            (("preference", *weights, *logits), 2, b"not allowed with argument"),
            (("preference", *logits, *logits), 2, b"requires exactly one"),
            (("preference", "--logits", "0", "-1/2"), 2, b"expected 3 arguments"),
            (("preference", *logits, "0"), 2, b"unrecognized arguments"),
            (("decision", *weights), 2, b"apply only to controlled preference"),
            (("reference", "--logits", "-1/2", "0", "0"), 2, b"apply only to controlled preference"),
            (("preference", *weights, "--span", "1"), 2, b"apply only to controlled mixture"),
            (("preference", "--weights", "1", "0", "2"), 1, b"strictly positive"),
            (("preference", "--weights", "1", "-1/2", "2"), 1, b"strictly positive"),
            (("preference", "--logits", "0", "-Infinity", "2"), 1, b"three finite"),
            (("preference", "--logits", "0", "-1/0", "2"), 1, b"three finite"),
        )
        for args, status, diagnostic in cases:
            with self.subTest(args=args):
                proc = subprocess.run(
                    [sys.executable, "-m", "gnn_models", "controlled", *args],
                    capture_output=True,
                    check=False,
                )
                self.assertEqual((proc.returncode, proc.stdout), (status, b""))
                self.assertIn(diagnostic, proc.stderr)
                self.assertNotIn(b"Traceback", proc.stderr)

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

    def test_shared_preferences_reverse_the_action_at_the_predicted_crossing(self):
        ref = ControlledReference().verify()
        prior = F(1, 4)
        base = decision(ref, prior)
        A = rational(ref["A"])
        # At this prior the law difference is positive on outcomes 0 and 1,
        # negative on 2. On logits (t, t, 0), the gap has slope -TV.
        t_star = F(base["gap_0_minus_1"]) / F(base["forecast_tv"])
        for step, preferred in [(-F(1, 1000), 1), (F(1, 1000), 0)]:
            with self.subTest(step=step):
                t = t_star + step
                report = preference_report(ref, prior, logits=(t, t, 0))
                self.assertEqual(report["decision_status"], "separated")
                self.assertEqual(report["preferred_action"], preferred)
                gap = Decimal(report["gap_0_minus_1"])
                identity = Decimal(report["gap_from_neutral_0_minus_1"])
                self.assertAlmostEqual(gap, identity, delta=Decimal("1e-55"))
                self.assertAlmostEqual(float(gap), float(-step * F(11, 50)), places=15)
                for action, neutral in zip(report["actions"], base["actions"], strict=True):
                    self.assertEqual(action["outcomes"], neutral["outcomes"])
                    r = F(action["state_0"])
                    ambiguity = -sum(
                        float(row[s] * p) * math.log(row[s])
                        for row in A
                        for s, p in enumerate((r, 1 - r))
                    )
                    expected = energy(A, r, [float(t), float(t), 0])
                    self.assertAlmostEqual(float(action["ambiguity"]), ambiguity, places=14)
                    self.assertAlmostEqual(float(action["risk"]), expected - ambiguity, places=14)
                    self.assertAlmostEqual(float(action["efe"]), expected, places=14)

    def test_outcome_weights_are_normalized_and_match_the_log_odds_crossing(self):
        ref = ControlledReference().verify()
        for weights, preferred in [((11, 11, 10), 1), ((6, 6, 5), 0)]:
            with self.subTest(weights=weights):
                report = preference_report(ref, F(1, 4), weights=weights)
                self.assertEqual(
                    list(map(F, report["outcome_preferences"])),
                    [F(weight, sum(weights)) for weight in weights],
                )
                self.assertEqual(report["preferred_action"], preferred)
                expected_correction = (11 / 50) * math.log(weights[0] / weights[-1])
                self.assertAlmostEqual(
                    float(report["expected_log_preference_difference_0_minus_1"]),
                    expected_correction,
                    places=14,
                )
                self.assertAlmostEqual(
                    Decimal(report["gap_0_minus_1"]),
                    Decimal(report["gap_from_neutral_0_minus_1"]),
                    delta=Decimal("1e-55"),
                )

    def test_uniform_preferences_match_neutral_costs_and_actions(self):
        ref = ControlledReference().verify()
        for prior in (F(1, 4), F(1, 15), F(1, 15) + F(1, 10**60)):
            with self.subTest(prior=prior):
                base = decision(ref, prior)
                report = preference_report(ref, prior, weights=(2, 2, 2))
                self.assertEqual(report, preference_report(ref, prior, logits=(-3, -3, -3)))
                self.assertEqual(report["schema"], "gnn-controlled-preference-comparison/v1")
                self.assertEqual(report["outcome_preferences"], ["1/3"] * 3)
                for key in (
                    "source_sha256", "record_sha256", "reader_revision", "forecast_tv",
                    "gap_0_minus_1", "preferred_action", "decision_status",
                ):
                    self.assertEqual(report[key], base[key])
                self.assertEqual(
                    [action["efe"] for action in report["actions"]],
                    [action["efe"] for action in base["actions"]],
                )

    def test_common_logit_shift_preserves_even_very_small_positive_support(self):
        ref = ControlledReference().verify()
        prior = F(1, 4)
        logits = (F(1, 10), F(1, 7), -1000)
        report = preference_report(ref, prior, logits=logits)
        with localcontext() as context:
            context.prec = 4
            shifted = preference_report(ref, prior, logits=tuple(t + 10**80 for t in logits))
        self.assertEqual(report, shifted)
        preferences = list(map(Decimal, report["outcome_preferences"]))
        self.assertTrue(all(p > 0 for p in preferences))
        self.assertAlmostEqual(sum(preferences), Decimal(1))

    def test_exact_logit_shifts_beyond_the_integer_string_limit(self):
        self.addCleanup(sys.set_int_max_str_digits, sys.get_int_max_str_digits())
        sys.set_int_max_str_digits(4300)
        ref = ControlledReference().verify()
        prior = F(1, 4)
        shift = 10**4300
        for logits in ((0, 0, 1), (0, F(1, 7), 1)):
            with self.subTest(logits=logits):
                unshifted = preference_report(ref, prior, logits=logits)
                shifted = tuple(t + shift for t in logits)
                self.assertEqual(preference_report(ref, prior, logits=shifted), unshifted)

        common = "1" + "0" * 4300
        self.assertEqual(
            preference_report(ref, prior, logits=(common, common, "1" + "0" * 4299 + "1")),
            preference_report(ref, prior, logits=("0", "0", "1")),
        )

    def test_tiny_positive_weights_keep_exact_probability_strings(self):
        self.addCleanup(sys.set_int_max_str_digits, sys.get_int_max_str_digits())
        sys.set_int_max_str_digits(4300)
        ref = ControlledReference().verify()
        report = preference_report(ref, F(1, 4), weights=("1e-4300", 1, 1))
        denominator = "2" + "0" * 4299 + "1"
        self.assertEqual(
            report["outcome_preferences"],
            [f"1/{denominator}"] + [f"{'1' + '0' * 4300}/{denominator}"] * 2,
        )
        self.assertTrue(all(Decimal(action["efe"]).is_finite() for action in report["actions"]))
        self.assertEqual(report["preferred_action"], 1)
        self.assertEqual(
            preference_report(ref, F(1, 4), weights=report["outcome_preferences"]),
            report,
        )

    @unittest.skipUnless(MIN_EMIN == 1 - 10**18, "requires the 64-bit Decimal exponent range")
    def test_softmax_retains_the_smallest_positive_normalized_preference(self):
        ref = ControlledReference().verify()
        prior = F(1, 4)
        logit = -2302585092994045861
        report = preference_report(ref, prior, logits=(0, 0, logit))
        self.assertEqual(
            Decimal(report["outcome_preferences"][2]), Decimal("1E-1000000000000000077")
        )
        with self.assertRaisesRegex(CatalogError, "positive outcome support"):
            preference_report(ref, prior, logits=(0, 0, logit - 1))

    @unittest.skipUnless(MIN_EMIN == 1 - 10**18, "requires the 64-bit Decimal exponent range")
    def test_softmax_resolves_exact_logits_straddling_the_zero_rounding_boundary(self):
        ref = ControlledReference().verify()
        prior = F(1, 4)
        n = 10**18 + 77
        ln10_below = F(
            "2.302585092994045684017991454684364207601101488628772976033327900967572609677352480"
        )
        ln10_above = ln10_below + F(1, 10**81)
        # The cutoff differs from -n*ln(10) by less than 10**-n in log space,
        # much less than the distance from either logit to -n*ln(10).
        report = preference_report(ref, prior, logits=(0, 0, str(-n * ln10_below)))
        self.assertEqual(Decimal(report["outcome_preferences"][2]), Decimal(f"1e-{n}"))
        with self.assertRaisesRegex(CatalogError, "positive outcome support"):
            preference_report(ref, prior, logits=(0, 0, str(-n * ln10_above)))

    def test_near_crossing_is_unresolved_but_identical_forecasts_are_exact(self):
        ref = ControlledReference().verify()
        prior = F(1, 4)
        crossing = F(decision(ref, prior)["tie_span"])
        for t in (crossing - F(1, 10**50), crossing, crossing + F(1, 10**50)):
            with self.subTest(t=t):
                report = preference_report(ref, prior, logits=(t, t, 0))
                self.assertGreater(F(report["forecast_tv"]), 0)
                self.assertEqual(report["decision_status"], "numerically_unresolved")
                self.assertIsNone(report["preferred_action"])
        report = preference_report(ref, F(1, 15), weights=(9, 2, 1))
        self.assertEqual(report["decision_status"], "identical_forecasts")
        self.assertIsNone(report["preferred_action"])
        self.assertEqual(Decimal(report["gap_0_minus_1"]), 0)

    def test_invalid_preferences_cannot_yield_a_finite_support_report(self):
        ref = ControlledReference().verify()
        for options, message in (
            ({}, "either"),
            ({"weights": (1, 1, 1), "logits": (0, 0, 0)}, "either"),
            ({"weights": (1, 0, 2)}, "strictly positive"),
            ({"weights": (1, -1, 2)}, "strictly positive"),
            ({"weights": (1, 2)}, "three finite"),
            ({"logits": (1, 2, "-Infinity")}, "three finite"),
            ({"logits": (0, 1, 0.5)}, "three finite"),
            ({"logits": (0, 1, Decimal("0.5"))}, "three finite"),
            ({"logits": (0, 1, "1__0")}, "three finite"),
            ({"logits": (0, 1, "1.0/2")}, "three finite"),
            ({"logits": (0, 1, "1/0")}, "three finite"),
        ):
            with self.subTest(options=options), self.assertRaisesRegex(CatalogError, message):
                preference_report(ref, F(1, 4), **options)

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
