"""Independent complete paths and decision rules for the compressed meter."""

import json
import subprocess
import sys
import unittest
from fractions import Fraction as F
from itertools import product

from gnn_models.controlled import ControlledReference, rational
from gnn_models.reports import compare_reports, report_decisions


def paths(data, prior, control, cost):
    """Condition the full joint path table on the first reading being zero."""
    a, b = (rational(data[key]) for key in ("A", "B"))
    joint = [[F(0)] * 3 for _ in range(3)]
    evidence = F(0)
    for i, j, y in product(range(2), range(2), range(3)):
        mass = (prior, 1 - prior)[i] * a[0][i] * b[j][i][control] * a[y][j]
        evidence += mass
        joint[y][1 - j] += mass
        joint[y][2] += cost * mass
    return [[v / evidence for v in row] for row in joint]


def exhaustive_risk(table, labels):
    return min(
        sum(row[rule[int(label)]] for row, label in zip(table, labels, strict=True))
        for rule in product(range(3), repeat=len(set(labels)))
    )


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ControlledReference().verify()

    def command(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "gnn_models", "controlled", *args],
            capture_output=True, text=True,
        )

    def test_default_source_binding_and_control_dependence(self):
        call = self.command("reports")
        self.assertEqual(call.returncode, 0, call.stderr)
        result = json.loads(call.stdout)
        for key in ("record_sha256", "source_sha256", "reader_revision"):
            self.assertEqual(result[key], self.data[key])
        first, second = (x["partitions"] for x in result["controls"])
        self.assertEqual(first["001"]["excess"], "0")
        self.assertEqual(second["001"]["excess"], "3/400")
        self.assertEqual(first["001"]["reports"][0]["common"], [0])
        self.assertEqual(second["001"]["reports"][0]["common"], [])
        self.assertLess(F(first["012"]["fine_risk"]), F(second["012"]["fine_risk"]))
        self.assertEqual(first["000"]["coarse_risk"], second["000"]["coarse_risk"])

    def test_ties_and_cost_free_deferral(self):
        result = self.command("reports", "--defer-cost", "2/35")
        self.assertEqual(result.returncode, 0, result.stderr)
        first = json.loads(result.stdout)["controls"][0]["partitions"]["012"]
        self.assertEqual(first["fine_optimal"][0], [0, 2])
        for control in report_decisions(self.data, F(1, 4), F(0))["controls"]:
            for entry in control["partitions"].values():
                self.assertEqual(entry["coarse_risk"], "0")
                self.assertTrue(all(2 in z["common"] for z in entry["reports"]))

    def test_all_meter_partitions_against_complete_rules(self):
        for prior, cost in product(
            (F(0), F(1, 15), F(1, 4), F(1, 2), F(1)),
            (F(0), F(1, 4), F(2, 35), F(1, 2), F(1)),
        ):
            report = report_decisions(self.data, prior, cost)
            for control, arm in enumerate(report["controls"]):
                table = paths(self.data, prior, control, cost)
                self.assertEqual(arm["joint_loss"], [list(map(str, r)) for r in table])
                fine = exhaustive_risk(table, "012")
                self.assertEqual(set(arm["partitions"]), {"012", "001", "010", "011", "000"})
                for labels, info in arm["partitions"].items():
                    coarse = exhaustive_risk(table, labels)
                    self.assertEqual(F(info["fine_risk"]), fine)
                    self.assertEqual(F(info["coarse_risk"]), coarse)
                    self.assertEqual(F(info["excess"]), coarse - fine)
                    self.assertEqual(sum(F(z["excess"]) for z in info["reports"]), coarse - fine)
                    self.assertEqual(all(z["common"] for z in info["reports"]), fine == coarse)

    def test_unused_output_and_stochastic_splitting(self):
        q = F(1, 3)
        result = compare_reports([[0, 1], [1, 0]], [[1 - q, q, 0], [q, 1 - q, 0]])
        self.assertEqual(result["excess"], "2/3")
        self.assertEqual(result["reports"][2], {
            "incoming": [], "optimal": [0, 1], "common": [0, 1], "excess": "0",
        })
        self.assertEqual(compare_reports([[-1]], [[1]])["excess"], "0")

    def test_pairwise_intersections_are_insufficient(self):
        q = F(1, 3)
        losses = [[0, 0, q], [q, 0, 0], [0, q, 0]]
        result = compare_reports(losses, [[1], [1], [1]])
        left, middle, right = map(set, result["fine_optimal"])
        self.assertTrue(left & middle and middle & right and left & right)
        self.assertEqual(result["reports"][0]["common"], [])
        self.assertEqual(result["reports"][0]["optimal"], [0, 1, 2])
        self.assertEqual(result["excess"], "1/3")

    def test_invalid_inputs_and_scope(self):
        for table, channel in [
            ([], []), ([[1]], [[1], [0]]), ([[0], [1, 1]], [[1], [1]]),
            ([[1]], [[2, -1]]), ([[1]], [[F(1, 2)]]), ([[0.0]], [[1]]),
            ([[1]], [[True]]), ([[1]], [[]]),
        ]:
            with self.subTest(table=table, channel=channel), self.assertRaises(ValueError):
                compare_reports(table, channel)
        for args in (
            ["reports", "--prior", "2"], ["reports", "--weight", "1/3"],
            ["reports", "--defer-cost", "-1/2"], ["reports", "--defer-cost", "1/0"],
            ["reports", "--defer-cost", "2"], ["policy", "--defer-cost", "1/2"],
        ):
            result = self.command(*args)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)
