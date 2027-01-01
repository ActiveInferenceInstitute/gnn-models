"""Check a random transition using joint paths and independent KL evaluations."""

import json
import subprocess
import sys
import unittest
from decimal import Context, Decimal, localcontext
from fractions import Fraction as F
from itertools import product

from gnn_models.controlled import ControlledReference, rational
from gnn_models.mixture import _Interval, _regime, _surprise, mixture_report


def decimal(p):
    return Decimal(p.numerator) / Decimal(p.denominator)


def joint_laws(data, prior, weight):
    """Sum paths through a coin, a transition and a second reading."""
    A, B = (rational(data[k]) for k in ("A", "B"))
    mass = [F(0), F(0)]
    outcomes = [F(0)] * 3
    for previous, action, state, reading in product(range(2), range(2), range(2), range(3)):
        path = (
            (prior, 1 - prior)[previous]
            * A[0][previous]
            * (weight, 1 - weight)[action]
            * B[state][previous][action]
            * A[reading][state]
        )
        mass[state] += path
        outcomes[reading] += path
    return [v / sum(mass) for v in mass], [v / sum(outcomes) for v in outcomes]


def kl(p, q):
    return sum(decimal(x) * decimal(x / y).ln() for x, y in zip(p, q, strict=True))


def direct_cost(likelihood, law, logits):
    """Expected negative log preference minus information about next state."""
    state, outcome = law
    z = sum(x.exp() for x in logits).ln()
    return sum(
        decimal(state[s] * row[s]) * (z - logits[i] - decimal(row[s] / outcome[i]).ln())
        for i, row in enumerate(likelihood)
        for s in (0, 1)
    )


class MixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ControlledReference().verify()

    def assert_enclosed(self, report, name, value):
        low, high = map(Decimal, report["bounds"][name])
        self.assertLessEqual(low, value, name)
        self.assertLessEqual(value, high, name)
        self.assertLess(high - low, Decimal("1e-24"), name)

    def test_compare_joint_paths_and_information_cost(self):
        A = rational(self.data["A"])
        with localcontext(Context(prec=90)):
            for prior, weight in product(
                map(F, ("0", "1/17", "1/4", "1")), map(F, ("1/3", "1/2", "4/5"))
            ):
                result = mixture_report(self.data, prior, weight, F(1))
                for key in ("source_sha256", "record_sha256", "reader_revision"):
                    self.assertEqual(result[key], self.data[key])
                laws = [joint_laws(self.data, prior, w) for w in (F(1), F(0), weight)]
                p, q, m = (law[1] for law in laws)
                self.assertEqual(list(map(F, result["mixed_outcomes"])), m)
                self.assertEqual(F(result["mixed_state_0"]), laws[2][0][0])
                w, v = decimal(weight), decimal(1 - weight)
                js = w * kl(p, m) + v * kl(q, m)
                self.assert_enclosed(result, "jensen_shannon", js)
                costs = [direct_cost(A, law, [Decimal(0)] * 3) for law in laws]
                gap = costs[0] - costs[1]
                self.assert_enclosed(result, "neutral_mixed_efe", costs[2])
                self.assert_enclosed(
                    result, "neutral_conditional_mean", w * costs[0] + v * costs[1]
                )
                self.assert_enclosed(result, "neutral_gap_0_minus_1", gap)
                self.assert_enclosed(result, "tie_with_0_at_gap", -js / v)
                self.assert_enclosed(result, "tie_with_1_at_gap", js / w)

                corners = []
                for d in product((Decimal(0), Decimal(1)), repeat=3):
                    a, b, c = (direct_cost(A, law, d) for law in laws)
                    corners.append(a - b)
                    self.assertLess(abs(w * a + v * b - c - js), Decimal("1e-80"))
                    self.assertEqual(c < min(a, b), -js / v < a - b < js / w)
                    for cost, law in zip((a, b, c), laws, strict=True):
                        shifted = direct_cost(A, law, [x + 13 for x in d])
                        self.assertLess(abs(cost - shifted), Decimal("1e-80"))
                self.assert_enclosed(result, "minimum_gap", min(corners))
                self.assert_enclosed(result, "maximum_gap", max(corners))

    def test_pairwise_ties_need_different_shared_preferences(self):
        # Reach each endpoint separately. The opposite fixed action costs more.
        A = rational(self.data["A"])
        w = F(1, 3)
        laws = [joint_laws(self.data, F(1, 4), r) for r in (F(1), F(0), w)]
        result = mixture_report(self.data, F(1, 4), w, F(1))
        self.assertFalse(result["three_way_tie_possible"])
        with localcontext(Context(prec=90)):
            p, q = laws[0][1], laws[1][1]
            base = Decimal(result["bounds"]["neutral_gap_0_minus_1"][0])
            for i in (0, 1):
                target = Decimal(result["bounds"][f"tie_with_{i}_at_gap"][0])
                shift = (target - base) / decimal(F(result["forecast_tv"]))
                self.assertLess(abs(shift), 1)
                d = [
                    abs(shift) if (a < b) == (shift > 0) else Decimal(0)
                    for a, b in zip(p, q, strict=True)
                ]
                costs = [direct_cost(A, law, d) for law in laws]
                self.assertLess(abs(costs[i] - costs[2]), Decimal("1e-25"))
                self.assertGreater(costs[1 - i], costs[2])

    def test_strict_bounds_and_singletons(self):
        def classify(a, b, lo, hi):
            return _regime(*(_Interval(F(k), F(k)) for k in (a, b, lo, hi)))

        self.assertEqual(classify(-2, 2, 0, 0), "none")
        self.assertEqual(classify(-2, -1, -1, 1), "none")
        self.assertEqual(classify(1, 2, -1, 1), "none")
        self.assertEqual(classify(-1, 0, -1, 1), "some")
        self.assertEqual(classify(-2, 2, -1, 1), "some")
        self.assertEqual(classify(0, 0, -1, 1), "all")

    def test_equal_forecasts_and_tiny_nonzero_distances(self):
        exact = F(1, 15)
        tie = mixture_report(self.data, exact, F(1, 3), F(1))
        self.assertTrue(tie["three_way_tie_possible"])
        self.assertEqual(tie["strict_win"], "none")
        self.assertEqual(tie["bounds"]["jensen_shannon"], ["0", "0"])
        for offset in (-1, 1):
            prior = exact + F(offset, 10**60)
            close = mixture_report(self.data, prior, F(1, 3), F(0))
            self.assertFalse(close["three_way_tie_possible"])
            self.assertGreater(F(close["forecast_tv"]), 0)
            self.assertEqual(close["strict_win"], "unresolved")

    def test_integer_enclosures_ignore_ambient_precision(self):
        with localcontext(Context(prec=90)):
            for n in range(10, 101):
                p = F(n, 100)
                interval = _surprise(p)
                value = -decimal(p).ln()
                self.assertLessEqual(decimal(interval.low), value)
                self.assertLessEqual(value, decimal(interval.high))
        args = self.data, F(1, 4), F(2, 3), F(1, 10)
        expected = mixture_report(*args)
        with localcontext(Context(prec=4)):
            self.assertEqual(mixture_report(*args), expected)

    def test_installed_command(self):
        cmd = [sys.executable, "-m", "gnn_models", "controlled"]
        for args, status in (
            ([], "some"),
            (["--span", "1/10"], "all"),
            (["--span", "0", "--weight", "4/5"], "none"),
            (["--prior", "1/15"], "none"),
        ):
            result = json.loads(subprocess.check_output([*cmd, "mixture", *args]))
            self.assertEqual(result["schema"], "gnn-controlled-mixture/v1")
            self.assertEqual(result["strict_win"], status)
        for flag, bad in (
            ("--weight", "1/0"),
            ("--weight", "0"),
            ("--weight", "1"),
            ("--weight", "-1"),
            ("--span", "-1/2"),
            ("--span", "NaN"),
            ("--prior", "3/2"),
            ("--prior", "1/0"),
        ):
            failure = subprocess.run([*cmd, "mixture", flag, bad], check=False, capture_output=True)
            self.assertNotEqual(failure.returncode, 0)
            self.assertFalse(failure.stdout)
        for args in (
            ["policy", "--span", "1"],
            ["decision", "--weight", "1/3"],
            ["mixture", "--action-zero", "1/2", "1/2"],
        ):
            failure = subprocess.run([*cmd, *args], check=False, capture_output=True)
            self.assertEqual(failure.returncode, 2)
            self.assertFalse(failure.stdout)
