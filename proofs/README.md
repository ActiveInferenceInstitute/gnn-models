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

## How large must the loss be?

[FiniteReports.v](FiniteReports.v) gives an independent constructive Coq
proof for nonnegative rational tables. It computes a minimizing action by
searching an explicit nonempty list. Use one entry per reading, output and
action. Write each joint loss as an integer $J_{ya}$ divided by the
same positive unit count $L$. Write each channel probability as
$G_{yz}/D$, where the nonnegative integer counts in each row sum to
the same positive $D$. The integer statement itself also permits zero
row sums, which have no probability interpretation.

Let $R$ be the sum of the row minima in the integer loss table and
$B$ the corresponding minimum sum after pooling with the **counts**.
The exact additional expected loss is
$(B - D R)/(L D)$. The theorem `loss_and_equality` proves
$D R \le B$ and characterizes equality by the same common-decision
test as the Lean proof. No conversion between the two kernels is assumed.

The `obstruction` theorem gives a quantitative certificate. Fix a single
output $z$. Suppose that for **every** candidate decision $a$
there is at least one incoming reading $y$ satisfying

$$
G_{yz} (J_{ya} - \min_b J_{yb}) \geq k .
$$

Then the overall increase is at least $k/(L D)$. Different decisions
can have different witnesses. Only the witness for the selected decision
is charged. Summing the penalties of all the alternatives would overstate
the guarantee. The certificate is sufficient, and can be conservative when
the excess is spread across several readings.

### A sharp certificate for the meter

Under control one, merging readings 0 and 1 gives the following witnesses
in units of 1/1200. The channel is deterministic, so $D=1$.

| Decision after grouping | Witness reading | Cost on that row | Best on that row | Excess |
|---|---:|---:|---:|---:|
| State 0 | 1 | 152 | 71 | 81 |
| State 1 | 1 | 132 | 71 | 61 |
| Defer | 0 | 85 | 76 | 9 |

The weakest of these three witnesses gives 9 units. The computed risk
rises from 191 to 200 units, attaining the bound exactly. Under control
zero the same grouping preserves all 174 units. See the
[decision experiment](../docs/reference/reports.md#explore-the-decisions-offline).

### Replay the independent proof and model checks

From the repository root with CPython 3.14 or later, generate a single
Coq file. The [generator](../scripts/check_reports.py) reads the verified
meter, clears the denominators without rounding and appends two matrix
equalities and ten comparisons for the five partitions under each control.

```sh
mkdir -p output
PYTHONPATH=src python3 scripts/check_reports.py > output/Check.v
node --stack-size=4608 node_modules/.bin/jscoq run -l output/Check.v
```

This example assumes that an optional jsCoq 0.17.1 installation is
available at the indicated path. Point Node at its actual location if
installed elsewhere. The larger stack accommodates reductions on unary
natural numbers. Require a successful exit and 19 occurrences of
`Closed under the global context`. Seven come from the standalone proof
and twelve from the generated examples. Running the catalog tests alone
checks the input generation. Kernel checking is a separate step.

The proof validates integer arithmetic and the supplied model examples.
It does not verify the Python interpreter, sensor calibration or the
reader's interpretation of arbitrary GNN files.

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
