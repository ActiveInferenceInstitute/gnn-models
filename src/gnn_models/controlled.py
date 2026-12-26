"""Verify a controlled filtering reference by exact latent-path enumeration."""

from decimal import Decimal
from fractions import Fraction
from importlib.resources import files

from .catalog import CatalogError, json_object, require_record_gates, sha256

ASSETS = {
    "source": "controlled_observation.gnn.md",
    "record": "controlled_observation.record.json",
    "reference": "reference.json",
}


def rational(value):
    if isinstance(value, list):
        return [rational(item) for item in value]
    return Fraction(str(value))


def rational_text(value):
    """Format an exact rational without the integer-to-string digit limit."""
    if isinstance(value, int) and not isinstance(value, bool):
        value = Fraction(value)
    if isinstance(value, Fraction):
        if value.denominator == 1:
            return str(Decimal(value.numerator))
        return f"{Decimal(value.numerator)}/{Decimal(value.denominator)}"
    return str(value)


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
        require_record_gates(record)

        extracted = record["extraction"]
        if (
            extracted.get("num_state_factors") != 1
            or extracted.get("num_observation_modalities") != 1
        ):
            raise CatalogError("Controlled reference requires one state factor and one observation modality")
        if rational(extracted["C_vector"]) != [0, 0, 0]:
            raise CatalogError("Controlled reference requires three neutral preference logits")
        for name, key in (("D", "D_vector"), ("A", "A_matrix"), ("B", "B_matrix")):
            if rational(extracted[key]) != rational(reference[name]):
                raise CatalogError(f"Extracted {name} differs from the independent rational reference")
        if extracted["matrix_provenance"]["B"]["declared_order"] != reference["transition_axes"]:
            raise CatalogError("Extracted transition axes differ from the controlled reference")

        prior, likelihood, transition = (rational(reference[name]) for name in ("D", "A", "B"))
        # This fixture certifies exactly one path per action. Validate before
        # indexing so bools and negative subscripts cannot stand in for labels.
        cases = reference.get("cases")
        if not isinstance(cases, list) or len(cases) != 2:
            raise CatalogError("Controlled reference requires two action cases")
        seen = set()
        for case in cases:
            if not isinstance(case, dict):
                raise CatalogError("Controlled case must be an object")
            observations, actions = case.get("observations"), case.get("actions")
            if (observations != [0, 2] or any(type(i) is not int for i in observations)
                    or not isinstance(actions, list) or len(actions) != 1
                    or type(actions[0]) is not int or actions[0] not in (0, 1)
                    or actions[0] in seen):
                raise CatalogError("Expected observations [0, 2] and distinct actions 0 and 1")
            (action,) = actions
            seen.add(action)
            result = enumerate_filter(prior, likelihood, transition, case["observations"], action)
            if result != case["posteriors"]:
                raise CatalogError("Rational filtering result differs from the declared reference")
        return reference


def outcome_law(likelihood, state):
    """Project a state distribution through the observation columns."""
    return [sum(a * p for a, p in zip(row, state, strict=True)) for row in likelihood]


def forecast(reference, prior):
    """Stop after reading zero, before observing the second outcome."""
    if not isinstance(prior, Fraction) or not 0 <= prior <= 1:
        raise CatalogError("Expected a rational prior in [0, 1]")
    likelihood, transition = (rational(reference[key]) for key in ("A", "B"))
    if any(value <= 0 for row in likelihood for value in row):
        raise CatalogError("The crossing requires strictly positive likelihoods")
    # At x = P(first state 0 | observation 0), the difference in predicted
    # state 0 probabilities is x*d0 + (1-x)*d1, affine in x.
    d0, d1 = (row[0] - row[1] for row in transition[0])
    if not d0 > 0 > d1:
        raise CatalogError("The reference must have a single interior crossing")
    l0, l1 = likelihood[0]
    tie = -l1 * d1 / (l0 * d0 - l1 * d1)
    x = prior * l0 / (prior * l0 + (1 - prior) * l1)
    predicted = [x * transition[0][0][a] + (1 - x) * transition[0][1][a] for a in (0, 1)]
    return likelihood, x, tie, predicted


def compare_actions(reference, prior):
    """Compare final state 1 at a common observation for the verified binary fixture."""
    likelihood, x, tie, predicted = forecast(reference, prior)
    outcomes = []
    for index, (left, right) in enumerate(likelihood):
        posterior = [right * (1 - q) / (left * q + right * (1 - q)) for q in predicted]
        outcomes.append({
            "observation": index,
            "state_1": list(map(rational_text, posterior)),
            "difference": rational_text(posterior[1] - posterior[0]),
        })
    return {
        "schema": "gnn-controlled-comparison/v1",
        "source_sha256": reference["source_sha256"],
        "record_sha256": reference["record_sha256"],
        "prior_state_0": rational_text(prior),
        "first_observation": 0,
        "first_state_0": rational_text(x),
        "tie_prior": rational_text(tie),
        "actions": [0, 1],
        "predicted_state_0": list(map(rational_text, predicted)),
        "outcomes": outcomes,
    }
