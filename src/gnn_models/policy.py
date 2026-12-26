"""Distinguish setting a control from observing a state-dependent policy choice."""

from fractions import Fraction

from .controlled import forecast, outcome_law, rational, rational_text


def _trajectory(likelihood, transition, initial, action):
    """Propagate one distribution over the earlier state, then condition on each reading."""
    q = sum(initial[i] * transition[0][i][action] for i in (0, 1))
    mass = outcome_law(likelihood, (q, 1 - q))
    return {
        "initial_state_0": rational_text(initial[0]),
        "predicted_state_0": rational_text(q),
        "reading_mass": list(map(rational_text, mass)),
        "state_0_by_reading": [
            rational_text(row[0] * q / prob) for row, prob in zip(likelihood, mass, strict=True)
        ],
    }


def policy_report(reference, prior, action_zero):
    """Use P(action=0 | earlier state=i) in state order after the first reading."""
    if len(action_zero) != 2 or not all(
        isinstance(p, Fraction) and 0 <= p <= 1 for p in action_zero
    ):
        raise ValueError("expected two rational selection probabilities in [0, 1]")
    likelihood, x, _, _ = forecast(reference, prior)
    transition = rational(reference["B"])
    initial = (x, 1 - x)
    actions = []
    for a in (0, 1):
        weights = [
            p * (s if a == 0 else 1 - s)
            for p, s in zip(initial, action_zero, strict=True)
        ]
        mass = sum(weights)
        selected = None
        if mass:
            updated = [weight / mass for weight in weights]
            selected = _trajectory(likelihood, transition, updated, a)
        actions.append({
            "action": a,
            "selection_probability": rational_text(mass),
            "set": _trajectory(likelihood, transition, initial, a),
            "observed": selected,
        })
    return {
        "schema": "gnn-controlled-policy/v1",
        "source_sha256": reference["source_sha256"],
        "record_sha256": reference["record_sha256"],
        "reader_revision": reference["reader_revision"],
        "first_observation": 0,
        "prior_state_0": rational_text(prior),
        "action_zero_given_state": list(map(rational_text, action_zero)),
        "actions": actions,
    }
