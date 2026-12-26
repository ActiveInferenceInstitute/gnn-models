"""Exact terminal decision risks for finite reports and stochastic recoding."""

from fractions import Fraction

from .controlled import forecast, rational_text


def _matrix(rows):
    if not isinstance(rows, (tuple, list)) or not rows:
        raise ValueError("expected a nonempty rational table")
    for row in rows:
        if (
            not isinstance(row, (tuple, list))
            or not row
            or len(row) != len(rows[0])
            or any(type(x) not in (int, Fraction) for x in row)
        ):
            raise ValueError("expected a rectangular table of exact rational numbers")


def _best(row):
    minimum = min(row)
    return [i for i, value in enumerate(row) if value == minimum]


def compare_reports(joint_loss, channel):
    """Compare Bayes risks for J[reading, decision] and G[reading, report].

    J already includes the probability of each reading. G is row-stochastic.
    All indices are zero based. An unused output permits every decision.
    """
    _matrix(joint_loss)
    _matrix(channel)
    if len(joint_loss) != len(channel) or any(
        min(row) < 0 or sum(row) != 1 for row in channel
    ):
        raise ValueError("expected one probability distribution per reading")

    fine = sum(map(min, joint_loss))
    coarse = 0
    reports = []
    choices = [_best(row) for row in joint_loss]
    for weights in zip(*channel, strict=True):
        incoming = [i for i, weight in enumerate(weights) if weight > 0]
        pooled = [
            sum(weights[i] * column[i] for i in incoming)
            for column in zip(*joint_loss, strict=True)
        ]
        common = set(range(len(pooled)))
        for i in incoming:
            common.intersection_update(choices[i])
        risk = min(pooled)
        coarse += risk
        reports.append({
            "incoming": incoming,
            "optimal": _best(pooled),
            "common": sorted(common),
            "excess": rational_text(
                risk - sum(weights[i] * min(joint_loss[i]) for i in incoming)
            ),
        })
    return {
        "fine_risk": rational_text(fine),
        "coarse_risk": rational_text(coarse),
        "excess": rational_text(coarse - fine),
        "fine_optimal": choices,
        "reports": reports,
    }


# Restricted growth strings enumerate the five partitions without label permutations.
_PARTITIONS = ("012", "001", "010", "011", "000")


def report_decisions(data, prior, defer_cost):
    """Classify the next state after a fixed control and a recoded second reading."""
    if type(defer_cost) not in (int, Fraction) or not 0 <= defer_cost <= 1:
        raise ValueError("expected a rational deferral cost in [0, 1]")
    likelihood, _, _, predictions = forecast(data, prior)
    controls = []
    for control, predicted in enumerate(predictions):
        losses = []
        for left, right in likelihood:
            zero = left * predicted
            one = right * (1 - predicted)
            losses.append([one, zero, (zero + one) * defer_cost])
        comparisons = {}
        for labels in _PARTITIONS:
            groups = sorted(set(labels))
            channel = [[int(label == group) for group in groups] for label in labels]
            comparisons[labels] = compare_reports(losses, channel)
        controls.append({
            "control": control,
            "predicted_state_0": rational_text(predicted),
            "joint_loss": [list(map(rational_text, row)) for row in losses],
            "partitions": comparisons,
        })
    return {
        "schema": "gnn-controlled-reports/v1",
        "source_sha256": data["source_sha256"],
        "record_sha256": data["record_sha256"],
        "reader_revision": data["reader_revision"],
        "first_observation": 0,
        "prior_state_0": rational_text(prior),
        "decisions": ["state_0", "state_1", "defer"],
        "defer_cost": rational_text(defer_cost),
        "controls": controls,
    }
