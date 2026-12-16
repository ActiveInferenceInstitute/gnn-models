"""Emit the Coq development with checks generated from the verified meter."""

from fractions import Fraction
from pathlib import Path

from gnn_models.controlled import ControlledReference
from gnn_models.reports import report_decisions

UNIT = 1200


def units(value):
    scaled = Fraction(value) * UNIT
    if scaled.denominator != 1 or scaled < 0:
        raise ValueError("expected a nonnegative multiple of 1/1200")
    return str(scaled.numerator)


def vector(entries):
    return "[" + ";".join(entries) + "]"


def check(name, statement):
    return f"Example {name} : {statement}.\nProof. reflexivity. Qed.\nPrint Assumptions {name}.\n"


def certificates():
    reference = ControlledReference().verify()
    report = report_decisions(reference, Fraction(1, 4), Fraction(1, 4))
    yield f'(* Meter {report["source_sha256"]} *)'
    yield f'(* Record {report["record_sha256"]} *)'
    for index, control in enumerate(report["controls"]):
        name = f"table{index}"
        data = vector(vector(map(units, row)) for row in control["joint_loss"])
        yield check(f"entries_{index}", f"{name} = {data}")
        losses = f"0 [1;2] (losses {name})"
        for code, row in control["partitions"].items():
            if len(code) != 3 or any(x not in "012" for x in code):
                raise ValueError("expected three meter labels")
            labels, outputs = vector(code), vector(sorted(set(code)))
            channel = f"(fun y z => if nth y {labels} 0 =? z then 1 else 0)"
            fine, coarse = units(row["fine_risk"]), units(row["coarse_risk"])
            if int(coarse) - int(fine) != int(units(row["excess"])):
                raise ValueError("inconsistent risk difference")
            equation = f"(risk meter {losses}, grouped meter {outputs} {losses} {channel})"
            yield check(f"report_{index}_{code}", f"{equation} = ({fine}, {coarse})")


if __name__ == "__main__":
    source = Path(__file__).resolve().parents[1] / "proofs" / "FiniteReports.v"
    print(source.read_text(encoding="utf-8"))
    print("\n".join(certificates()))
