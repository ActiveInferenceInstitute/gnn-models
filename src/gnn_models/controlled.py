"""Verify a controlled filtering reference by exact latent-path enumeration."""

from fractions import Fraction
from importlib.resources import files

from .catalog import CatalogError, json_object, sha256

ASSETS = {
    "source": "controlled_observation.gnn.md",
    "record": "controlled_observation.record.json",
    "reference": "reference.json",
}


def rational(value):
    if isinstance(value, list):
        return [rational(item) for item in value]
    return Fraction(str(value))


def normalized(mass):
    total = sum(mass)
    if not total:
        raise CatalogError("Controlled reference has zero predictive probability")
    return [str(weight / total) for weight in mass]


def enumerate_filter(D, A, B, observations, action):
    """Sum each joint latent-state path without using a backend prediction."""
    observed_now, observed_next = observations
    first_mass = [prior * likelihood for prior, likelihood in zip(D, A[observed_now], strict=True)]
    second_mass = [
        sum(
            first_mass[previous] * B[state][previous][action] * A[observed_next][state]
            for previous in range(len(D))
        )
        for state in range(len(D))
    ]
    return [normalized(first_mass), normalized(second_mass)]


class ControlledReference:
    def __init__(self):
        self.data = files("gnn_models").joinpath("data", "controlled")

    def asset(self, name):
        return self.data.joinpath(ASSETS[name]).read_bytes()

    def verify(self):
        reference = json_object(self.asset("reference"))
        if reference["schema"] != "gnn-controlled-reference/v1":
            raise CatalogError("Unsupported controlled reference schema")
        source = self.asset("source")
        raw = self.asset("record")
        if sha256(source) != reference["source_sha256"] or sha256(raw) != reference["record_sha256"]:
            raise CatalogError("Controlled reference source or record digest mismatch")
        record = json_object(raw)
        if (
            record["schema"] != "gnn-model-record/v1"
            or record["source"]["sha256"] != sha256(source)
            or record["source"]["bytes"] != len(source)
            or record["gnn"]["commit"] != reference["reader_revision"]
            or record["compliant"] is not True
            or record["extraction_errors"] != []
        ):
            raise CatalogError("Controlled reference requires a source-bound clean model record")

        extracted = record["extraction"]
        for name, key in (("D", "D_vector"), ("A", "A_matrix"), ("B", "B_matrix")):
            if rational(extracted[key]) != rational(reference[name]):
                raise CatalogError(f"Extracted {name} differs from the independent rational reference")
        if extracted["matrix_provenance"]["B"]["declared_order"] != reference["transition_axes"]:
            raise CatalogError("Extracted transition axes differ from the controlled reference")

        prior, likelihood, transition = (rational(reference[name]) for name in ("D", "A", "B"))
        for case in reference["cases"]:
            (action,) = case["actions"]
            result = enumerate_filter(prior, likelihood, transition, case["observations"], action)
            if result != case["posteriors"]:
                raise CatalogError("Rational filtering result differs from the declared reference")
        return reference
