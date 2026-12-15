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
