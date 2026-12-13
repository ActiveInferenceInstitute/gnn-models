# Reading the graphical abstracts

The [cover](manuscript/figures/cover.svg) highlights one of fifteen equal angles. The fraction is the initial probability of state zero where both actions give identical predictions after the first reading. The surrounding curves are decorative. The colored sectors do not encode sampled frequencies.

| PDF page | Figure | How to check the marks |
| --- | --- | --- |
| 2 | [Corpus selection](manuscript/figures/census.svg) | Count the [candidate paths](../evidence/upstream-corpus.json) from one. Files 20, 23 and 39 match the three `upstream_path` values in the [catalog](../src/gnn_models/data/catalog.json). The 7.5% inclusion fraction describes a purposive sample. |
| 3 | [Observation updates](manuscript/figures/updates.svg) | Read each strip from state zero upward. The label `s1 · 1/5` means state one carries a fifth of the mass. A zero probability has zero width. The two factor sizes and two observation sizes are independent structural checks. [Exact outcomes](../evidence/study.json) |
| 4 | [Two transitions](manuscript/figures/prediction.svg) | The separate [controlled model](../src/gnn_models/data/controlled/reference.json) begins with prior 1/4 on state zero. After reading zero, state one has probability 1/3. Its predicted mass is 4/15 or 19/30. Reading two raises this to 28/39 or 133/144. |
| 5 | [Prior sensitivity](manuscript/figures/sensitivity.svg) | Each curve fixes a second reading and plots the final probability of state one under action one minus that under action zero. Line segments connect exact calculations on the 121 priors `i/120`. The [proof](manuscript/02_methods.md#how-rapidly-does-the-contrast-change) establishes the sign of the derivative between points. |

## Reproduce the common crossing

From an installed checkout run these commands. The [command reference](reference/catalog.md#compare-the-actions-under-another-prior) documents each output field.

```sh
gnn-models controlled compare --prior 0
gnn-models controlled compare --prior 1/15
gnn-models controlled compare --prior 1/4
```

The three contrasts are negative at zero, all vanish at 1/15 and are positive at 1/4. At the crossing both predictions put 11/20 on state zero. The [local slopes](manuscript/03_results.md#equal-crossing-different-sensitivity) quantify how quickly the curves separate. The contrast alone supplies no reward or preference.

## Audit the pictures

Run `PYTHON=python3 ./run.sh check` from the repository root with Python 3.14 or later. The [study](../scripts/study.py) regenerates the drawings in memory through [the plate generator](../scripts/plates.py), then checks the retained bytes. The [geometry tests](../tests/test_plates.py) inspect the selected paths, strip widths, prediction heights and all 363 plotted coordinates. [Independent arithmetic tests](../tests/test_sensitivity.py) enumerate latent paths and differentiate the mass ratios directly. A change to the model or census also requires checking the labels and captions before accepting new SVG files.

[Build the full paper](manuscript/README.md) · [Documentation](README.md)
