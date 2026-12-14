"""One-step decisions for the verified, neutral controlled meter."""

from decimal import Context, Decimal, localcontext
from fractions import Fraction

from .controlled import forecast


def _number(ratio):
    return Decimal(ratio.numerator) / Decimal(ratio.denominator)


def _kl(p, q):
    return sum(
        _number(pi) * _number(pi / qi).ln() for pi, qi in zip(p, q, strict=True) if pi
    )


def _entropy(p):
    return -sum(_number(pi) * _number(pi).ln() for pi in p if pi)


def _forecast(A, state):
    return [sum(a * p for a, p in zip(row, state, strict=True)) for row in A]


def decision(data, prior):
    """Compare costs in nats. The policy mixture is fixed, independent of prior."""
    A, posterior, _, predictions = forecast(data, prior)
    evidence = prior * A[0][0] + (1 - prior) * A[0][1]
    states = [[q, 1 - q] for q in predictions]
    outcomes = [_forecast(A, state) for state in states]
    difference = [a - b for a, b in zip(*outcomes, strict=True)]
    tv = sum(map(abs, difference)) / 2
    neutral = [Fraction(1, 3)] * 3
    uniform = [Fraction(1, 2)] * 2
    weights = [Fraction(2, 3), Fraction(1, 3)]
    # Preserve guard digits relative to forecast separation. A rational prior
    # extremely close to a crossing can round to the crossing in binary64.
    with localcontext(Context(prec=60)) as context:
        context.prec = 60 + max(0, -_number(tv).adjusted()) if tv else 60
        entropies = [_entropy(column) for column in zip(*A, strict=True)]

        def efe(candidate):
            return _kl(_forecast(A, candidate), neutral) + sum(
                _number(p) * h for p, h in zip(candidate, entropies, strict=True)
            )

        def future(candidate, prediction):
            return _kl(candidate, prediction) + efe(candidate)

        vfe = -_number(evidence).ln()  # exact first posterior
        policy_kl = _kl(weights, uniform)
        costs = [efe(state) for state in states]
        gap = costs[0] - costs[1]
        report = {
            "schema": "gnn-controlled-decision/v1",
            "source_sha256": data["source_sha256"],
            "record_sha256": data["record_sha256"],
            "reader_revision": data["reader_revision"],
            "units": "nats",
            "observation": 0,
            "prior_state_0": str(prior),
            "posterior_state_0": str(posterior),
            "observation_mass": str(evidence),
            "vfe": str(vfe),
            "policy_weights": list(map(str, weights)),
            "policy_prior": list(map(str, uniform)),
            "policy_kl": str(policy_kl),
            "actions": [
                {
                    "action": i,
                    "state_0": str(state[0]),
                    "outcomes": list(map(str, outcomes[i])),
                    "efe": str(costs[i]),
                    "future_at_prediction": str(future(state, state)),
                    "future_at_uniform": str(future(uniform, state)),
                }
                for i, state in enumerate(states)
            ],
            "gfe_at_prediction": str(
                vfe
                + policy_kl
                + sum(_number(w) * cost for w, cost in zip(weights, costs, strict=True))
            ),
            "forecast_tv": str(tv),
            "gap_0_minus_1": str(gap),
            "preferred_action": None,
            "tie_span": None,
            "tie_logits": None,
        }
        if not tv:
            report["decision_status"] = "identical_forecasts"
        elif abs(gap) <= _number(tv) * Decimal("1e-45"):
            report["decision_status"] = "numerically_unresolved"
        else:
            span = abs(gap) / _number(tv)
            report.update(
                decision_status="separated",
                preferred_action=int(gap > 0),
                tie_span=str(span),
                tie_logits=[
                    str(span) if v and (v > 0) == (gap > 0) else "0" for v in difference
                ],
            )
        return report
