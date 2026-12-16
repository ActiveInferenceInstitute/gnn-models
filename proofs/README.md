# When does observing the choice reverse the forecast?

Take the [controlled meter](../src/gnn_models/data/controlled/controlled_observation.gnn.md).
The first reading is zero. In the two earlier states the probabilities
of action zero are 3/4 and 1/4. Compare forecasts of *next state zero*,
subtracting action one's forecast from action zero's forecast.

| Starting probability of state zero | Imposed action gap | Observed action gap |
| --- | --- | --- |
| Below 1/19 | Negative | Negative |
| 1/19 | Negative | Zero |
| Between 1/19 and 1/15 | Negative | Positive |
| 1/15 | Zero | Positive |
| Above 1/15 | Positive | Positive |

The state likelihood ratio of reading zero is 6. Taking the selected
action as further evidence multiplies those odds by 3 for action zero
or 1/3 for action one. For a starting probability p, the earlier state
probabilities become 18p/(1+17p) and 2p/(1+p). Imposing either action
leaves the first update at 6p/(1+5p).

The [Lean source](Selection.lean) evaluates the updates from the raw
likelihoods and the two transition columns. `Meter.factors` factors both
forecast gaps. `Meter.ties` and `Meter.window` locate both zeros and
prove the strict reversal interval. `Meter.update_order` proves strict
monotonicity for any common next reading whose two likelihoods are
positive. Equal inputs also give equal posteriors.

This interval depends on the choice mechanism. It describes probability
order, independently of any preferences or objective. The proof takes
the numbers as inputs. Its connection to the packaged file is tested
by rational comparisons in [the policy tests](../tests/test_policy.py).

## When is the mixed cost strictly lower?

[Mixture.lean](Mixture.lean) takes a weighted mean of the two costs minus
a fixed advantage J. The [decision example](../docs/reference/catalog.md#when-does-a-mixed-transition-beat-both-actions)
identifies J with the weighted Jensen–Shannon divergence. The theorem
`Meter.Mixture.window` assumes the cost identity and derives both strict
thresholds. `triple` shows when all three costs can agree. Given a closed
interval of reachable gaps, `uniform` and `reachable` decide whether every
or at least one gap lies in the open winning interval. Both results
allow a singleton attainable interval.

The [finite preference theorem](https://github.com/ActiveInferenceInstitute/fep_formal/blob/bc337962001d74595072688f724893c432d7db77/specs/mathematical-foundations/Continuity.lean)
establishes the attainable interval separately. The proofs here cover
comparison algebra. Formalizing the entropy identity, support conditions
and composition is tracked in [FEP Formal #399](https://github.com/ActiveInferenceInstitute/fep_formal/issues/399).
[The numerical tests](../tests/test_mixture.py) sum joint paths and
evaluate information and cost independently of the interval calculation.

## When does report compression preserve the decision?

[CommonAction.lean](CommonAction.lean) extends the
[two-action setting](https://github.com/ActiveInferenceInstitute/fep_formal/pull/417)
to any nonempty finite decision set. Let $J_{ya}$ be the loss for
decision $a$ weighted by the probability of reading $y$. Let $G_{yz}$ be
a nonnegative channel whose rows sum to one. Define the pooled risk
table $B_{za}=\sum_y G_{yz}J_{ya}$ and choose any minimizing decision
$b_z$ for each output. The increase in optimal risk is

$$
\sum_z \min_a B_{za} - \sum_y \min_a J_{ya}
= \sum_{z,y}G_{yz}\left(J_{y b_z}-\min_a J_{ya}\right).
$$

Every term is nonnegative. Equality holds precisely when each output has
at least one decision minimizing every incoming row with positive channel
weight. An unused output admits any decision. A second recoding cannot
reverse a strict increase in risk. The `two_steps` theorem proves that
two stages preserve risk together exactly when each stage preserves it.

Pairwise overlap is insufficient. Take three readings of probability 1/3
and three decisions. Each reading excludes a different decision at unit
loss and assigns zero loss to the other two. Each pair shares an optimum.
Pooling all three raises the risk from zero to 1/3. The
[tests](../tests/test_reports.py) include this example, stochastic
splitting, unused outputs and the [meter calculation](../docs/reference/reports.md).

## Reproduce the checks

Run `PYTHON=python3 ./run.sh check` from the repository root with
Python 3.14 or later. To check the real-valued identities, use a prepared
Lean 4.36.0 environment with Mathlib v4.36.0 at
`fc4f59e577feb1a4956671bc04ac18aaaf8cd842`. The
[FEP Formal Lean project](https://github.com/ActiveInferenceInstitute/fep_formal/tree/d5c9d0a0256464ad160883a1025d005809a03c9b/lean)
provides one compatible environment. Once its Mathlib cache is ready,
set `LEAN_PROJECT` to that project's absolute directory and run from
the gnn-models root.

```sh
for proof in "$PWD/proofs/Selection.lean" "$PWD/proofs/Mixture.lean" "$PWD/proofs/CommonAction.lean"; do
    (cd "$LEAN_PROJECT" && lake env lean -DwarningAsError=true "$proof") || exit 1
done
```

The four dependency reports each for selection and mixture and the six
for report compression should contain only `propext`,
`Classical.choice` and `Quot.sound`. The optional proof has no effect
on the Python package or its command output.
