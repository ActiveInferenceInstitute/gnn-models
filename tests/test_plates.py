"""Source values, geometry and reproducibility of the manuscript plates."""

import json
import unittest
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

from gnn_models.catalog import Catalog
from gnn_models.controlled import ControlledReference, compare_actions
from scripts.plates import census_plate, plates

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "docs/manuscript"


class PrintFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()
        cls.census = json.loads((ROOT / "evidence/upstream-corpus.json").read_bytes())
        cls.cases = [cls.catalog.verify(key) for key in cls.catalog.entries]
        cls.art = plates(cls.census, cls.catalog, cls.cases)

    def marks(self, name, key):
        return ET.fromstring(self.art[f"{name}.svg"]).findall(f".//*[@data-{key}]")

    def test_config_order_and_retained_figures(self):
        config = (PAPER / "config.yaml").read_text()
        order = [
            line.split("/")[-1] for line in config.splitlines() if "- image:" in line
        ]
        self.assertEqual(order, list(self.art))
        self.assertEqual(len(set(self.art.values())), 5)
        for name, svg in self.art.items():
            self.assertEqual(svg.encode(), (PAPER / "figures" / name).read_bytes())
        sectors = self.marks("cover", "sector")
        self.assertEqual(len(sectors), 15)
        self.assertEqual(
            sum(s.get("fill") == sectors[0].get("fill") for s in sectors), 1
        )

    def test_reject_a_mislabelled_case_order(self):
        with self.assertRaisesRegex(ValueError, "case order"):
            plates(self.census, self.catalog, self.cases[::-1])

    def test_census_admits_only_the_selected_files(self):
        marks = self.marks("census", "path")
        self.assertEqual([m.get("data-path") for m in marks], self.census["paths"])
        self.assertEqual(
            {m.get("data-path") for m in marks if m.get("data-selected") == "1"},
            {item["upstream_path"] for item in self.catalog.entries.values()},
        )
        paths = list(self.census["paths"])
        paths[19] = "unselected.md"
        with self.assertRaisesRegex(ValueError, "selection"):
            census_plate({"paths": paths}, self.catalog)

    def test_observation_strip_widths_and_prediction_heights(self):
        rows = self.marks("updates", "mass")
        self.assertEqual(len(rows), 9)
        for mark in rows:
            key = mark.get("data-model")
            case = self.catalog.verify(key)["result"]
            values = (
                case["posterior"]
                if mark.get("data-row") == "Posterior"
                else json.loads(self.catalog.asset(key, "record"))["extraction"][
                    "D_vector"
                ]
            )
            target = Fraction(values[int(mark.get("data-state"))])
            self.assertEqual(Fraction(mark.get("data-mass")), target)
            self.assertEqual(Fraction(mark.get("width")), 650 * target)
        marks = self.marks("prediction", "mass")
        self.assertEqual(
            [m.get("data-mass") for m in marks],
            ["1/3", "4/15", "28/39", "19/30", "133/144"],
        )
        for m in marks:
            self.assertAlmostEqual(
                float(m.get("cy")),
                694 - 472 * float(Fraction(m.get("data-mass"))),
                places=3,
            )

    def test_each_of_the_363_plotted_contrasts(self):
        curves = self.marks("sensitivity", "reading")
        self.assertEqual([c.get("data-reading") for c in curves], ["0", "1", "2"])
        ref = ControlledReference().verify()
        points = [curve.get("points").split() for curve in curves]
        self.assertEqual([len(row) for row in points], [121] * 3)
        for i in range(121):
            outcomes = compare_actions(ref, Fraction(i, 120))["outcomes"]
            for series, row in zip(points, outcomes, strict=True):
                x, y = map(float, series[i].split(","))
                self.assertEqual(x, 108 + 6 * i)
                self.assertAlmostEqual(
                    y, 550 - 470 * float(Fraction(row["difference"])), places=4
                )
                self.assertEqual(y == 550, i == 8)
