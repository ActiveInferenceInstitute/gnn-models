# Catalog and command reference

| Command | Standard output |
| --- | --- |
| `gnn-models list` | Versioned catalog with the upstream origin, source revision, licensing, asset digests, scientific reference, and limitations |
| `gnn-models show ID` | Catalog entry for the exact ID |
| `gnn-models source ID` | Validated original Markdown bytes |
| `gnn-models record ID` | Original serialized public model record |
| `gnn-models verify [ID]` | JSON list of checked reference results |

Unknown IDs, inconsistent records, and integrity failures exit 1 and produce diagnostics on standard error. CLI usage errors exit 2. Both exports verify the source-to-record binding and scientific expectation before emitting bytes. IDs remain stable across catalog releases. Compare the catalog revision and source SHA when reproducing an experiment.

Rational probabilities are serialized as strings. State and observation indices are zero based and follow source order. Absolute tolerance is zero for the catalog's rational reference. A scientific runtime should declare its floating-point tolerance and return its entire posterior in this order.

## Controlled reference

The list command exports the exact packaged catalog bytes. The manifest's
release field describes the legacy data release. The installed package version
is available through Python distribution metadata.

Use gnn-models controlled with source, record, or reference to export the
corresponding bytes. The gnn-models controlled verify command verifies all
three assets. The controlled case has its own gnn-controlled-reference/v1
identity, with an explicit reader revision, source and record hashes,
transition axes, and rational filtered posteriors. The archived catalog and its
three input identities retain their exact byte bindings.

## Compare the actions under another prior

`gnn-models controlled compare` uses the packaged prior of 1/4 for state
zero. Supply `--prior 1/15` for the tie or `--prior 0` to reverse the
ordering. The argument accepts an integer, decimal or fraction in [0, 1].
Varying the prior leaves the packaged source, record and reference untouched.

The `gnn-controlled-comparison/v1` JSON names both original digests and the
prior used. The first observation is zero. `first_state_0` is the filtered
probability before the transition. `predicted_state_0` gives the two
predictions in action order. Each outcome contains the second observation,
the two updated probabilities of state one in that order and their signed
difference (action one minus action zero). Probabilities and differences are
rational strings. No backend run is implied.

The [derivation](../manuscript/02_methods.md#varying-the-prior) explains
why every reading ties at the same prior. The sensitivity calculation is
specific to this two-state fixture with positive likelihoods.

## Which action costs less before the next reading?

```sh
gnn-models controlled decision
gnn-models controlled decision --prior 1/15
```

Use `compare` to condition on a particular second reading. Use `decision` to
average over all possible second readings. Both commands use the same binary
model and the same first reading, zero. The input prior refers to state zero
before that reading. The default is 1/4. Both commands first verify the
controlled reference, including its three zero preference logits.

The `gnn-controlled-decision/v1` report preserves the reader, source and
record identifiers. Probabilities and total variation use rational strings.
Logarithmic costs use decimal strings in nats. Action indices are zero-based.
Minimize cost. A positive `gap_0_minus_1` favors action one.

| Field | Interpretation at the default prior |
| --- | --- |
| `vfe` | Variational free energy at the posterior after reading zero, about 1.491655. |
| `actions[].efe` | One-step expected free energy, about 0.910489 and 0.884991 in action order. |
| `actions[].future_at_prediction` | The future part of the generalized objective evaluated at the predicted state law. It equals the corresponding expected cost. |
| `actions[].future_at_uniform` | The same future part at a uniform candidate law, about 0.990775 and 0.904850. |
| `gfe_at_prediction` | Generalized objective including the past and the policy divergence, about 2.450277. The example fixes weights (2/3, 1/3) and prior (1/2, 1/2) independently of the model prior. |
| `forecast_tv` | Total variation of the two outcome distributions, 11/50. |
| `tie_span`, `tie_logits` | The minimum range and one attaining vector for a common change of preference, about (0.115901, 0.115901, 0). |

The [derivation](../manuscript/02_methods.md) explains why adding a constant
to every logit leaves the comparison unchanged. A tiny increase along the
same direction crosses the tie. The command keeps at least 60 decimal digits
during the evaluation, adding precision for small forecast distances.
The logarithmic results are numerical approximations. If the absolute gap
per unit of total variation is at most 1e-45, the command reports
`numerically_unresolved` and withholds the optimizer. When the outcome
laws coincide exactly at prior 1/15, every common preference preserves
equality. In that case `identical_forecasts` has no preferred action and
both threshold fields are null. A strict preference reversal is impossible.

This comparison uses the one-step, neutral-preference convention of this
meter. The two policy weights and the uniform trial are declared examples.
They are independent of any external inference engine.

### What if the two actions share a nonuniform preference?

Use `gnn-models controlled preference` to assign one preference distribution
to readings zero, one and two, in that order. Supply exactly one of
`--weights W0 W1 W2` (three strictly positive, dimensionless weights,
normalized to sum to one) or `--logits L0 L1 L2` (three finite logits in
nats, normalized by softmax). These options apply only to `controlled
preference`. Values may be integers, finite decimals (optionally with an
`e` exponent), or `n/d` fractions with a positive integer denominator.
Negative logits can be passed directly. As with `controlled decision`,
`--prior` refers to state zero before the first reading and defaults to 1/4.
For every rational CLI option (`--prior`, `--defer-cost`, `--action-zero`,
`--weight`, `--span`, `--weights` and `--logits`), a nonzero decimal in
exponent notation may move the decimal point at most 10,000 places beyond
either end of the written digits.
This input limit prevents a short argument from expanding into a huge integer.
It does not limit written integer or fraction digits, and zero significands
need no expansion. The same rule applies to preference strings in Python.
It is separate from the requirement for positive outcome support. Neither
the neutral decision command nor the verified model record changes.

```sh
gnn-models controlled preference --weights 1 1 1
gnn-models controlled preference --logits 1/10 1/10 0
gnn-models controlled preference --logits 3/20 3/20 0
gnn-models controlled preference --logits -17/20 -17/20 -1
gnn-models controlled preference --prior 1/15 --weights 6 6 5
```

The first command reproduces the neutral costs and favors action one.
The next two show the preference crossing: `1/10` still favors action one,
while `3/20` favors action zero. The negative logits in the fourth command
give exactly the same report as the third. The final example ties because
the forecasts coincide at prior 1/15.

The same calculation is available as `preference_report` in Python, where
inputs can be integers, `Fraction` values, or strings:

```python
from fractions import Fraction
from gnn_models.controlled import ControlledReference
from gnn_models.decision import preference_report

reference = ControlledReference().verify()
prior = Fraction(1, 4)
for t in ("1/10", "3/20"):
    report = preference_report(reference, prior, logits=(t, t, 0))
    print(report["preferred_action"])  # 1, then 0
```

The `gnn-controlled-preference-comparison/v1` report identifies the same
verified inputs. For each action $i$, it reports outcome risk
$D_{KL}(P_i\Vert C)$ and expected ambiguity
$\mathbb{E}_{Q_i}[H(P(O\mid S))]$, where $Q_i$ is the predicted state law,
$P_i$ the predicted reading law and $C$ the shared preference. Their sum
is `efe`. All costs and gaps are decimal strings in nats. The normalized
`outcome_preferences` give exact numerator/denominator strings for weights,
even for very small positive probabilities, and decimal approximations for
nonuniform logits. The exact weight strings can be reused as inputs even
when they exceed Python's integer-string conversion limit. Logit
probabilities are rounded after normalization, using extra working
precision when needed to decide which way to round. A logit range that
causes any reported probability to round to zero is rejected.

The direct `gap_0_minus_1` is compared with `gap_from_neutral_0_minus_1`,
computed separately as the neutral gap minus
$\sum_o (P_0(o)-P_1(o))\log C(o)$. The log normalizer drops out of this sum,
so adding the same constant to every logit leaves the result unchanged.
At the default prior, logits $(t,t,0)$ reduce the neutral gap by
$t\,(11/50)$: the crossing is the neutral gap divided by $11/50$, about
0.115901 nats. Uniform preferences recover the neutral costs and ranking.

At prior 1/15 the laws are identical and there is no preferred action.
For distinct forecasts, a gap within $10^{-45}$ times the forecast total
variation of zero, or disagreement between the two gap calculations by
more than this tolerance, is `numerically_unresolved`. Neither case selects
an action.

## Was the action chosen or set externally?

```sh
gnn-models controlled policy
gnn-models controlled policy --prior 1/17 --action-zero 3/4 1/4
gnn-models controlled policy --action-zero 1/2 1/2
gnn-models controlled policy --action-zero 0 0
```

The two arguments of `--action-zero` are the probabilities of action
zero in states zero and one after the first reading, in that order.
Their defaults are 3/4 and 1/4. The complementary probabilities give
action one. This is a declared selection model for a worked example.
It leaves the bundled record, original filtering command and prospective
decision calculation unchanged.

In `gnn-controlled-policy/v1`, each action has its own
`selection_probability` given the first reading. The `set` trajectory
treats the action as imposed. The `observed` trajectory also conditions
on the choice. Each trajectory reports the earlier state zero probability,
the prediction, the probabilities of readings zero through two and the
posterior state zero probability after each such reading. Values are
rational strings. If selection probability is zero, `observed` is null.

At the default prior, action zero has probability 7/12. Reading two
gives posterior state zero probabilities 11/39 under `set` and 29/71
under `observed`. At prior 1/17 the two action rankings reverse for
all three readings. The state-independent example makes the two routes
identical. All statements assume the same transitions and likelihood
conditional on state and action under both routes.

With the default selection probabilities, try `--prior 1/19` for a tie
only in the observed forecasts and `--prior 1/15` for a tie only in
the imposed forecasts. The signs disagree strictly between these
values. See the [sign table and Lean proof](../../proofs/README.md).
Changing the selection probabilities changes the calculation.

## When does a mixed transition beat both actions?

After reading zero, let a state-independent coin pick transition zero
with probability $w$ and transition one otherwise. Consider two timings.
If the branch is revealed before forecasting the next reading, average
the two conditional costs. If the branch remains hidden, propagate
through the mixed transition and evaluate the resulting state law.
The latter describes an additional experiment with the existing two
kernels. The bundled GNN record still declares two controls.

```sh
gnn-models controlled mixture --span 1/10
gnn-models controlled mixture --span 1
gnn-models controlled mixture --span 0 --weight 4/5
gnn-models controlled mixture --prior 1/15
```

The prior defaults to 1/4. Supply an interior rational weight on action
zero (default 1/2) and a nonnegative rational logit range budget in nats
(default 1). The four examples give `strict_win` values of `all`, `some`,
`none` and `none`. These describe the shared preferences for which the
hidden mixture beats both fixed actions. In the last example the three
forecasts and costs coincide for every shared preference.

### What changes when the coin is hidden?

Write $p,q$ for the two outcome laws and $m=wp+(1-w)q$. The corresponding
predicted state law is mixed with the same weights. Minimize one-step
[expected free energy](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/blob/8e6e29c0d3d3d8edae9d59058535f39492d86d49/ontology.source.json#L1308)
using the preceding risk plus ambiguity convention. The preference
cross-entropy and expected ambiguity are affine in the forecast. The
remaining entropy term gives

$$
w C_0 + (1-w) C_1 - C_m
= H(m) - wH(p) - (1-w)H(q)
= w D_{KL}(p\Vert m) + (1-w) D_{KL}(q\Vert m) = J .
$$

Thus the difference equals the information the reading carries about
the coin. At the default prior and weight, the conditional mean is
about 0.897740 nats, the mixed cost 0.869161 and $J$ about 0.028579
under neutral preferences. The amount $J$ is invariant under a shared
preference change. This experiment holds the past observation fixed.
It introduces neither state-dependent action evidence nor the policy
divergence of the generalized objective.

### Why pairwise ties can be misleading

Write $g=C_0-C_1$ at neutral preferences and $D$ for total variation
between $p$ and $q$. With one shared logit increment of range at most
$L$, the [attainable gap](https://github.com/ActiveInferenceInstitute/fep_formal/blob/bc337962001d74595072688f724893c432d7db77/specs/mathematical-foundations/continuity.md#exactly-which-action-gaps-can-a-shared-preference-reach)
runs through the closed interval $[g-LD,g+LD]$. For any such gap
$\Delta$, the mixed cost beats both endpoints precisely when

$$
-J/(1-w) < \Delta < J/w .
$$

At the default parameters both boundaries are reachable, near −0.057158
and +0.057158 nats. Each gives a tie with one action. A simultaneous tie
would require $J=0$, impossible for distinct forecasts with interior
weights. At prior 1/15 both predicted states coincide, so $J$ and the
gap both vanish. Equal outcome laws alone need not give equal ambiguity
costs in a general observation model.

### How to read the report

`gnn-controlled-mixture/v1` binds the source, record and reader revision.
State probabilities, outcome probabilities and `forecast_tv` are exact
rational strings. Each pair under `bounds` encloses **one** scalar, lower
then upper. The minimum and maximum reachable gaps have separate pairs.
The two `tie_with_*_at_gap` values give the open window boundaries
independently of the available budget. A boundary may lie outside the
reachable interval.

The command bounds each surprise $-\log p$ by summing the odd powers
of $t=(1-p)/(1+p)$ through exponent 319 with coefficients $2/k$.
Nonnegative powers and terms are rounded outward in units of $10^{-32}$.
The remaining tail is at most $2t^{321}/(321(1-t^2))$. The comparison
uses rational endpoints before outward decimal formatting. If the
bounds cannot distinguish strict contact from overlap, the result is
`unresolved`. Only exact equality of the forecasts sets
`three_way_tie_possible` in this meter. See the
[comparison proofs and their assumptions](../../proofs/README.md#when-is-the-mixed-cost-strictly-lower).

## Which readings can share a report?

`gnn-models controlled reports --defer-cost 1/4` evaluates the terminal
cost of classifying the next state after receiving a compressed observation.
It enumerates all five partitions under both imposed controls. Read the
[report guide](reports.md) for the loss table, exact examples, ties and
the finite decision criterion.
