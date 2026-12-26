"""Joint one-step comparisons for an unobserved random transition."""

from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, Context, Decimal
from fractions import Fraction

from .controlled import forecast, outcome_law, rational_text


@dataclass(frozen=True)
class _Interval:
    low: Fraction
    high: Fraction

    def __add__(self, other):
        return _Interval(self.low + other.low, self.high + other.high)

    def __sub__(self, other):
        return _Interval(self.low - other.high, self.high - other.low)

    def scale(self, factor):
        a, b = self.low * factor, self.high * factor
        return _Interval(min(a, b), max(a, b))

    def bounds(self):
        def endpoint(x, direction):
            ctx = Context(prec=30, rounding=direction)
            return str(ctx.divide(Decimal(x.numerator), Decimal(x.denominator)))

        return [endpoint(self.low, ROUND_FLOOR), endpoint(self.high, ROUND_CEILING)]


_ZERO = _Interval(Fraction(0), Fraction(0))


def _ceil(n, d):
    return -(-n // d)


def _surprise(p):
    """Enclose -log(p) by summing 2 atanh((1-p)/(1+p)) outwards.

    Integer powers are scaled by 10^32. After exponent 319, replace
    every remaining series denominator by 321 for a geometric upper bound.
    """
    if not 0 < p <= 1:
        raise ValueError("expected a positive probability")
    t = (1 - p) / (1 + p)
    n, d = t.numerator, t.denominator
    scale = 10**32
    lower, upper = n * scale // d, _ceil(n * scale, d)
    low = high = 0
    for k in range(1, 321, 2):
        low += 2 * lower // k
        high += _ceil(2 * upper, k)
        lower = lower * n * n // (d * d)
        upper = _ceil(upper * n * n, d * d)
    high += _ceil(2 * upper * d * d, 321 * (d * d - n * n))
    return _Interval(Fraction(low, scale), Fraction(high, scale))


def _entropy(probabilities):
    return sum((_surprise(p).scale(p) for p in probabilities if p), _ZERO)


def _regime(left, right, lower, upper):
    """Compare the attainable closed interval to an open winning interval."""
    if lower.low >= upper.high:
        return "none"
    if lower.high >= upper.low:
        return "unresolved"
    if left.low > lower.high and right.high < upper.low:
        return "all"
    if right.high <= lower.low or left.low >= upper.high:
        return "none"
    intersects = right.low > lower.high and left.high < upper.low
    reaches_outside = left.high <= lower.low or right.low >= upper.high
    if intersects and reaches_outside:
        return "some"
    return "unresolved"


def mixture_report(data, prior, weight, span):
    """Compare a mixture of the two verified kernels to both branches.

    The state-independent coin selects action zero with probability weight.
    Evaluate the mixed state law before observing the coin or second reading.
    """
    if not isinstance(weight, Fraction) or not 0 < weight < 1:
        raise ValueError("expected a rational weight strictly between zero and one")
    if not isinstance(span, Fraction) or span < 0:
        raise ValueError("expected a nonnegative rational span")
    likelihood, posterior, _, (x, z) = forecast(data, prior)
    other = 1 - weight
    mixed = weight * x + other * z

    def outcomes(state):
        return outcome_law(likelihood, (state, 1 - state))

    p, q, m = map(outcomes, (x, z, mixed))
    distance = sum(abs(a - b) for a, b in zip(p, q, strict=True)) / 2
    h0, h1 = map(_entropy, zip(*likelihood, strict=True))
    normalizer = _surprise(Fraction(1, 3))

    def cost(state, entropy):
        ambiguity = h0.scale(state) + h1.scale(1 - state)
        return normalizer - entropy + ambiguity

    hp, hq, hm = map(_entropy, (p, q, m))
    c0, c1 = cost(x, hp), cost(z, hq)
    mean = c0.scale(weight) + c1.scale(other)
    if distance:
        gap = c0 - c1
        js = hm - hp.scale(weight) - hq.scale(other)
        js = _Interval(max(Fraction(0), js.low), js.high)
    else:
        # In this binary model equal outcomes imply equal predicted states
        # or identical likelihood columns. Either gives equal ambiguities.
        gap = js = _ZERO

    radius = _Interval(span * distance, span * distance)
    left, right = gap - radius, gap + radius
    lower, upper = js.scale(-1 / other), js.scale(1 / weight)
    return {
        "schema": "gnn-controlled-mixture/v1",
        "source_sha256": data["source_sha256"],
        "record_sha256": data["record_sha256"],
        "reader_revision": data["reader_revision"],
        "units": "nats",
        "observation": 0,
        "prior_state_0": rational_text(prior),
        "posterior_state_0": rational_text(posterior),
        "weight_action_0": rational_text(weight),
        "span_budget": rational_text(span),
        "mixed_state_0": rational_text(mixed),
        "mixed_outcomes": list(map(rational_text, m)),
        "forecast_tv": rational_text(distance),
        "three_way_tie_possible": not distance,
        "strict_win": _regime(left, right, lower, upper),
        "bounds": {
            "neutral_conditional_mean": mean.bounds(),
            "neutral_mixed_efe": cost(mixed, hm).bounds(),
            "jensen_shannon": js.bounds(),
            "neutral_gap_0_minus_1": gap.bounds(),
            "minimum_gap": left.bounds(),
            "maximum_gap": right.bounds(),
            "tie_with_0_at_gap": lower.bounds(),
            "tie_with_1_at_gap": upper.bounds(),
        },
    }
