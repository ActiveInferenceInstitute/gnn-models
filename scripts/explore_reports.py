"""Build a self-contained meter experiment from the verified controlled model."""

import json
from fractions import Fraction
from pathlib import Path

from gnn_models.controlled import ControlledReference
from gnn_models.reports import report_decisions


def experiment():
    model = ControlledReference().verify()
    priors = ("0", "1/17", "1/15", "1/4", "1/2", "1")
    costs = ("0", "1/10", "1/4", "1/2", "1")
    return {
        "priors": priors,
        "costs": costs,
        "cases": [
            report_decisions(model, Fraction(p), Fraction(c))
            for p in priors for c in costs
        ],
    }


def render():
    template = Path(__file__).with_name("reports.html").read_text(encoding="utf-8")
    payload = json.dumps(experiment(), separators=(",", ":"), allow_nan=False)
    return template.replace("<!--model-data-->", payload.replace("<", r"\u003c"))


if __name__ == "__main__":
    print(render())
