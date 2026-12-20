"""One-step decisions and shared preference experiments for the controlled meter."""

import re
from decimal import (
    MAX_EMAX,
    MAX_PREC,
    MIN_EMIN,
    ROUND_CEILING,
    ROUND_FLOOR,
    Context,
    Decimal,
    localcontext,
)
from fractions import Fraction

from .catalog import CatalogError
from .controlled import forecast, outcome_law


def _rational_pattern(digits):
    return re.compile(
        rf"([+-]?{digits})\s*/\s*({digits})"
        rf"|([+-]?(?:{digits}(?:\.(?:{digits})?)?|\.(?:{digits})))(?:[eE]([+-]?{digits}))?"
    )


_PREFERENCE_STRING = _rational_pattern(r"[0-9]+")
# Match the prior syntax of Fraction, including digit separators and Unicode digits.
_PRIOR_STRING = _rational_pattern(r"\d(?:_?\d)*")
_MAX_EXPONENT_PADDING = 10_000


def _number(ratio):
    return Decimal(ratio.numerator) / Decimal(ratio.denominator)


def _kl(p, q):
    return sum(
        _number(pi) * _number(pi / qi).ln() for pi, qi in zip(p, q, strict=True) if pi
    )


def _entropy(p):
    return -sum(_number(pi) * _number(pi).ln() for pi in p if pi)


def decision(data, prior):
    """Compare costs in nats. The policy mixture is fixed, independent of prior."""
    A, posterior, _, predictions = forecast(data, prior)
    evidence = prior * A[0][0] + (1 - prior) * A[0][1]
    states = [[q, 1 - q] for q in predictions]
    outcomes = [outcome_law(A, state) for state in states]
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
            return _kl(outcome_law(A, candidate), neutral) + sum(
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


def _rational_argument(text, pattern, error):
    match = pattern.fullmatch(text.strip())
    if match is None:
        raise CatalogError(error)
    numerator, denominator, significand, exponent = match.groups()
    if denominator is not None:
        # Decimal parses exact written digits without the int-string limit.
        divisor = int(Decimal(denominator))
        if not divisor:
            raise CatalogError(error)
        return Fraction(int(Decimal(numerator)), divisor)
    value = Decimal(significand)
    if not value or exponent is None:
        return Fraction(value)
    # Count only how far the exponent moves the point beyond written digits.
    # Parse the exponent itself as Decimal and compare before any expansion.
    whole, _, fractional = significand.lstrip("+-").partition(".")
    left = len(whole) - whole.count("_")
    right = len(fractional) - fractional.count("_")
    shift = Decimal(exponent)
    if not -left - _MAX_EXPONENT_PADDING <= shift <= right + _MAX_EXPONENT_PADDING:
        raise CatalogError(
            f"Decimal exponent would add more than {_MAX_EXPONENT_PADDING} unwritten zero places"
        )
    return Fraction(Decimal(f"{significand}e{int(shift)}"))


def _preference_prior(text):
    return _rational_argument(text, _PRIOR_STRING, "expected a rational prior in [0, 1]")


def _preference_fraction(value, error):
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return Fraction(value)
    if isinstance(value, str):
        return _rational_argument(value, _PREFERENCE_STRING, error)
    raise CatalogError(error)


def _rational_text(value):
    # Match Fraction's spelling without the int-string limit on large priors.
    if value.denominator == 1:
        return str(Decimal(value.numerator))
    return _preference_text(value)


def _preference_text(probability):
    if isinstance(probability, Fraction):
        # Exact integer-to-Decimal conversion avoids the integer string digit limit.
        return f"{Decimal(probability.numerator)}/{Decimal(probability.denominator)}"
    return str(probability)


def _logit_preferences(centered, report):
    # Estimate the input digit count from the reduced rationals, but only
    # spend more than a small guard on cases that need refinement.
    bits = max(
        max(value.numerator.bit_length(), value.denominator.bit_length())
        for value in centered
    )
    digits = (bits + 2) // 3  # 2**3 < 10
    guard = min(32, max(8, digits - report.prec))
    ratios = [(Decimal(v.numerator), Decimal(v.denominator)) for v in centered]
    lower, upper = report.copy(), report.copy()
    lower.rounding, upper.rounding = ROUND_FLOOR, ROUND_CEILING
    zero, one = Decimal(0), Decimal(1)

    while True:
        lower.prec = upper.prec = min(MAX_PREC, report.prec + guard)
        lower_total = upper_total = zero
        lower_weights, upper_weights, upper_logits = [], [], []
        for numerator, denominator in ratios:
            if numerator:
                lo = lower.divide(numerator, denominator)
                hi = upper.divide(numerator, denominator)
                exp_lo = lower.exp(lo)
                exp_hi = exp_lo if lo == hi else upper.exp(hi)
                # Decimal exp rounds to nearest, so step outward on both sides.
                lo_weight = max(zero, lower.next_minus(exp_lo))
                hi_weight = upper.next_plus(exp_hi)
            else:
                hi = zero
                lo_weight = hi_weight = one
            lower_weights.append(lo_weight)
            upper_weights.append(hi_weight)
            upper_logits.append(hi)
            lower_total = lower.add(lower_total, lo_weight)
            upper_total = upper.add(upper_total, hi_weight)

        # Use the opposite bound on the normalizer. Rounding the two resulting
        # bounds in the report context decides the rounding of the exact value.
        preferences = tuple(
            report.plus(upper.divide(weight, lower_total)) for weight in upper_weights
        )
        if not all(preferences):
            raise CatalogError("Logit range is too large to retain positive outcome support")
        if all(
            rounded == report.plus(lower.divide(weight, upper_total))
            for rounded, weight in zip(preferences, lower_weights, strict=True)
        ):
            log_total = upper.ln(upper_total)
            log_preferences = [
                report.plus(upper.subtract(value, log_total)) for value in upper_logits
            ]
            return preferences, log_preferences
        if upper.prec == MAX_PREC:
            raise CatalogError("Cannot resolve outcome preference rounding within Decimal precision limits")
        guard *= 2


def preference_report(data, prior, *, weights=None, logits=None):
    """Compare both imposed actions using one positive outcome preference law."""
    if (weights is None) == (logits is None):
        raise CatalogError("Supply either outcome preference weights or logits")
    values = weights if logits is None else logits
    error = "Expected three finite rational preferences in outcome order"
    if not isinstance(values, (list, tuple)) or len(values) != 3:
        raise CatalogError(error)
    values = tuple(_preference_fraction(value, error) for value in values)
    if weights is not None and min(values) <= 0:
        raise CatalogError("Outcome preference weights must be strictly positive")

    A, posterior, _, predictions = forecast(data, prior)
    states = [(p, 1 - p) for p in predictions]
    outcomes = [outcome_law(A, state) for state in states]
    difference = [p - q for p, q in zip(*outcomes, strict=True)]
    tv = sum(map(abs, difference)) / 2
    neutral = (Fraction(1, 3),) * 3
    highest = max(values)
    uniform = min(values) == highest
    with localcontext(Context(prec=60, Emin=MIN_EMIN, Emax=MAX_EMAX)) as context:
        context.prec += max(0, -_number(tv).adjusted()) if tv else 0
        entropies = [_entropy(column) for column in zip(*A, strict=True)]
        ambiguities = [
            sum(_number(p) * h for p, h in zip(state, entropies, strict=True))
            for state in states
        ]
        neutral_risks = [_kl(outcome, neutral) for outcome in outcomes]
        neutral_costs = [r + h for r, h in zip(neutral_risks, ambiguities, strict=True)]
        neutral_gap = neutral_costs[0] - neutral_costs[1]

        if uniform:
            preferences, risks, correction = neutral, neutral_risks, Decimal(0)
        elif weights is not None:
            total = sum(values)
            preferences = tuple(value / total for value in values)
            odds = tuple(value / highest for value in values)
            # Bound the size of log odds using ln(10) < 3.
            decades = -_number(min(odds)).adjusted()
            context.prec += Decimal(3 * (decades + 1)).adjusted()
            risks = [_kl(outcome, preferences) for outcome in outcomes]
            # The common log normalizer cancels in the expectation difference.
            correction = sum(
                _number(delta) * _number(odds_i).ln()
                for delta, odds_i in zip(difference, odds, strict=True)
            )
        else:
            # Center before rounding to preserve shifts even for large exact logits.
            centered = tuple(value - highest for value in values)
            context.prec += max(0, _number(-min(centered)).adjusted())
            preferences, log_preferences = _logit_preferences(centered, context)
            risks = [
                sum(
                    _number(p) * (_number(p).ln() - log_p)
                    for p, log_p in zip(outcome, log_preferences, strict=True)
                )
                for outcome in outcomes
            ]
            correction = _number(
                sum(delta * value for delta, value in zip(difference, centered, strict=True))
            )

        costs = [r + h for r, h in zip(risks, ambiguities, strict=True)]
        gap = costs[0] - costs[1]
        identity_gap = neutral_gap - correction
        tolerance = _number(tv) * Decimal("1e-45")
        preferred = None
        if not tv:
            status = "identical_forecasts"
        elif (
            min(abs(gap), abs(identity_gap)) <= tolerance
            or abs(gap - identity_gap) > tolerance
        ):
            status = "numerically_unresolved"
        else:
            status, preferred = "separated", int(gap > 0)
        return {
            "schema": "gnn-controlled-preference-comparison/v1",
            "source_sha256": data["source_sha256"],
            "record_sha256": data["record_sha256"],
            "reader_revision": data["reader_revision"],
            "units": "nats",
            "observation": 0,
            "prior_state_0": _rational_text(prior),
            "posterior_state_0": _rational_text(posterior),
            "outcome_preferences": list(map(_preference_text, preferences)),
            "actions": [
                {
                    "action": i,
                    "state_0": _rational_text(state[0]),
                    "outcomes": list(map(_rational_text, outcome)),
                    "risk": str(risk),
                    "ambiguity": str(ambiguity),
                    "efe": str(cost),
                }
                for i, (state, outcome, risk, ambiguity, cost) in enumerate(
                    zip(states, outcomes, risks, ambiguities, costs, strict=True)
                )
            ],
            "forecast_tv": _rational_text(tv),
            "gap_0_minus_1": str(gap),
            "neutral_gap_0_minus_1": str(neutral_gap),
            "expected_log_preference_difference_0_minus_1": str(correction),
            "gap_from_neutral_0_minus_1": str(identity_gap),
            "decision_status": status,
            "preferred_action": preferred,
        }
