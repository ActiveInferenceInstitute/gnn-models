# When can two meter readings share a report?

A sensor can send a short message instead of a full reading. Whether that
costs anything depends on the decision the receiver will make.

```sh
uv run --locked gnn-models controlled reports
uv run --locked gnn-models controlled reports --prior 1/15 --defer-cost 1/4
```

## Explore the decisions offline

From a source checkout, generate a single page and open it in a browser.

```sh
mkdir -p output
uv run --locked python scripts/explore_reports.py > output/meter.html
```

The [generator](../../scripts/explore_reports.py) verifies the controlled
model and stores the exact results for six priors and five deferral costs.
Change one input at a time. The black bar measures risk with all readings
available. The red extension measures the loss added by the selected
grouping. Both controls use the same scale. A binary classifier can always
ignore the report and choose the more probable state, so the best risk
cannot exceed one half. The fractions beside the bars preserve small changes
that can be narrower than a pixel.

Inspect **Exact inputs and scope** to recover the command and model hashes.
The browser selects among precomputed cases. For other rational inputs,
use the command above with your own prior and deferral cost.

## Fix a control, then classify the next state

Start with the [controlled meter](catalog.md#compare-the-actions-under-another-prior).
Update on the first reading, zero. Impose one control and predict the next
state. After receiving the second report, either predict state zero,
predict state one, or defer. A correct classification costs zero, a wrong
one costs one and deferring costs one quarter by default. These are terminal
losses. The [free-energy comparison](catalog.md#which-action-costs-less-before-the-next-reading)
evaluates a different objective before the second reading.

At the reference prior of 1/4, the fine risks are 29/200 for control zero
and 191/1200 for control one. The following entries are the **additional**
expected loss after compression. A digit at position y gives the message
for reading y. Equal digits identify readings that will be indistinguishable.

| Code | Readings grouped together | Control zero | Control one |
|---|---|---:|---:|
| `012` | None | 0 | 0 |
| `001` | 0 and 1 | 0 | 3/400 |
| `010` | 0 and 2 | 9/100 | 109/1200 |
| `011` | 1 and 2 | 3/200 | 61/1200 |
| `000` | All three | 21/200 | 109/1200 |

Under control zero, readings 0 and 1 both favor predicting state zero.
Combining them preserves the decision. Under control one, reading 0 favors
state zero and reading 1 favors deferral. Losing that distinction costs
3/400 per trial. The calculation weights all possible readings by their
probabilities conditional on the first reading and the selected control.

At prior 1/15 both controls predict state zero with probability 11/20,
so the two columns agree for every partition. At zero deferral cost,
deferral is always optimal and every partition preserves the risk.

## Read the output

The `gnn-controlled-reports/v1` object identifies the source, record,
reader revision, prior and cost. Each control includes its forecast and a
joint loss table. The rows index readings, the columns index the decisions
listed in `decisions`. Every probability and loss is an exact rational
string. The input `--defer-cost` accepts a rational number between zero and
one inclusive.

For each partition, `fine_optimal` records all minimizing decisions for
each reading, including ties. Each output report has an `incoming` list,
its own optimal decisions, their excess loss and the intersection
`common` of the incoming optima. A pooled optimum can be a poor decision
for one of the readings it conceals. Preservation requires a nonempty
intersection for every report. A zero-probability reading contributes a
zero row, so it imposes no choice.

## Proof and software scope

[CommonAction.lean](../../proofs/CommonAction.lean) proves the
[criterion](../../proofs/README.md#when-does-report-compression-preserve-the-decision)
for arbitrary finite tables and stochastic recoding. The CLI enumerates the
five deterministic partitions of this meter. The separate Python routine
[compare_reports](../../src/gnn_models/reports.py) accepts exact integer
or fraction tables with rows summing to one in the recoding channel.
[Independent tests](../../tests/test_reports.py) enumerate hidden paths
and complete decision rules. The theorem assumes the supplied joint loss
table. It does not verify the parser or the Python implementation.

## How much loss can one report certify?

For control one and code `001`, every available decision loses at least
9/1200 on at least one of the two incoming readings. The
[finite Coq proof and witnesses](../../proofs/README.md#how-large-must-the-loss-be)
show why this is a lower bound for the whole experiment. Here the measured
difference of 3/400 attains that bound. The same proof checks all five
groupings against the default rational tables when run with the generator.
