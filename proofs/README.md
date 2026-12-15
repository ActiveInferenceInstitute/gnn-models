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
proof="$PWD/proofs/Selection.lean"
(cd "$LEAN_PROJECT" && lake env lean -DwarningAsError=true "$proof")
```

The four dependency reports should contain only `propext`,
`Classical.choice` and `Quot.sound`. The optional proof has no effect
on the Python package or its command output.
