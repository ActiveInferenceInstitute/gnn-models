"""Keep the offline experiment tied to the installed catalog and the decision rule."""

import json
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

from gnn_models.controlled import ControlledReference
from gnn_models.reports import report_decisions


class ExplorerTests(unittest.TestCase):
    def test_offline_grid(self):
        script = Path(__file__).resolve().parents[1] / "scripts/explore_reports.py"
        page = subprocess.check_output([sys.executable, script], text=True)
        marker = '<script type="application/json" id="model">'
        self.assertEqual(page.count(marker), 1)
        self.assertNotIn("<!--model-data-->", page)
        self.assertNotIn("<script src", page)
        grid = json.loads(page.split(marker)[1].split("</script>")[0])
        self.assertEqual(grid["priors"], ["0", "1/17", "1/15", "1/4", "1/2", "1"])
        self.assertEqual(grid["costs"], ["0", "1/10", "1/4", "1/2", "1"])
        model = ControlledReference().verify()
        cases = [
            report_decisions(model, Fraction(p), Fraction(c))
            for p in grid["priors"] for c in grid["costs"]
        ]
        self.assertEqual(grid["cases"], cases)
        for case in cases:
            for control in case["controls"]:
                self.assertEqual(set(control["partitions"]), {"012", "001", "010", "011", "000"})
                for row in control["partitions"].values():
                    full, grouped = Fraction(row["fine_risk"]), Fraction(row["coarse_risk"])
                    self.assertLessEqual(full, grouped)
                    self.assertLessEqual(grouped, Fraction(1, 2))
                    self.assertEqual(grouped - full, Fraction(row["excess"]))
