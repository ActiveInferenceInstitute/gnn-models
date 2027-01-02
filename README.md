# gnn-models

**Preprint** · [DOI 10.5281/zenodo.25662379](https://doi.org/10.5281/zenodo.25662379) · [Methods manuscript](docs/manuscript/README.md)

**Cite v2027.1.1** · [All versions](https://doi.org/10.5281/zenodo.25308244) · [Archived v2026.12.16 DOI 10.5281/zenodo.25308245](https://doi.org/10.5281/zenodo.25308245) · [Releases](https://github.com/ActiveInferenceInstitute/gnn-models/releases)

Select a Generalized Notation Notation model by stable ID, export the original Markdown or its public core model record, and check a stated scientific expectation. The three included cases cover a fully observable process, noisy binary observations, and a factorized model. Installation includes the examples and their records. The catalog works offline with the Python standard library.

[Run a local check](#run-from-a-source-checkout) · [Follow the noisy observation](docs/tutorials/select-a-model.md) · [Read the data contract](docs/reference/catalog.md)

## Version 2027.1.1

Calendar version bump aligning `pyproject.toml`, `CITATION.cff`, `uv.lock`, and `.github/calendar-release.json` (`v2027.01.01`). Archived Zenodo version DOI `10.5281/zenodo.25308245` remains bound to `v2026.12.16`.

## Version 2026.12.16

Try `uv run --locked gnn-models controlled reports` to compare observation partitions and the decisions they permit. The [report reference](docs/reference/reports.md) describes the assumptions behind the bounds. Keep the case ID, source digest and record digest together when reusing a result.

## Install a release

Use Python 3.14 or 3.15 on Linux and an authenticated GitHub CLI with access
to [the repository releases](https://github.com/ActiveInferenceInstitute/gnn-models/releases).
The commands below select the latest wheel. To reproduce a study, set
`tag` to its published tag before downloading. Keep the tag and the wheel
digest with the result. Checkout examples use files from this repository.

```sh
repo=ActiveInferenceInstitute/gnn-models
tag="$(gh release view --repo "$repo" --json tagName --jq .tagName)"
downloads="$(mktemp -d)"
gh release download "$tag" --repo "$repo" --pattern 'gnn_models-*-py3-none-any.whl' --dir "$downloads"
uv tool install --python 3.14 --no-index "$downloads"/gnn_models-*-py3-none-any.whl
```

## Run from a source checkout

```sh
uv sync --locked --python 3.14
uv run --locked gnn-models list
uv run --locked gnn-models verify two_state_bistable
sample=$(mktemp -d)
uv run --locked gnn-models source two_state_bistable > "$sample/model.md"
uv run --locked gnn-models record two_state_bistable > "$sample/record.json"
uv run --locked gnn-models list > "$sample/catalog.json"
```

For observation zero, `result.posterior` in the first verification record
is `["4/5", "1/5"]`. The likelihood row is 0.8 and 0.2 and the prior is
uniform. Multiplication by the prior and normalization recover that row.
This calculation uses exact fractions. To check a native engine, pass all
three files to [gnn-execute](https://github.com/ActiveInferenceInstitute/gnn-execute#quick-start).
Keep the original bytes so the source and record digests still agree.

[Documentation](docs/README.md) · [Graphical abstracts](docs/graphical-abstracts.md) · [Methods manuscript](docs/manuscript/README.md) · [Citation](CITATION.cff) · [Attribution](NOTICE)

## Compare two actions

The package also includes an independent two-observation reference. The first
posterior is identical for both actions. The next posterior depends on the
chosen transition.

Continue in the same checkout and shell. For a release installation,
run the executable directly and choose a fresh export directory.

```sh
uv run --locked gnn-models controlled verify
uv run --locked gnn-models controlled source > "$sample/controlled.gnn.md"
uv run --locked gnn-models controlled record > "$sample/controlled.record.json"
uv run --locked gnn-models controlled reference > "$sample/controlled-reference.json"
uv run --locked gnn-models controlled compare --prior 1/15
```

With this alternative prior the first state-zero probability is `3/10`.
Both actions predict `11/20` for state zero, so the posterior differences
vanish for every second observation. The comparison leaves the exported
reference at its original prior.
The [command reference](docs/reference/catalog.md#compare-the-actions-under-another-prior)
defines the sign of the comparison and links to its derivation.

[Contributing](https://github.com/ActiveInferenceInstitute/.github/blob/main/CONTRIBUTING.md) · [Security policy](https://github.com/ActiveInferenceInstitute/.github/blob/main/SECURITY.md)

## Decide how much to report

Run `uv run --locked gnn-models controlled reports` to classify the next
state after an imposed control. With a deferral cost of 1/4, merging readings
zero and one costs nothing under control zero and adds 3/400 expected loss
under control one. [Compare all five partitions](docs/reference/reports.md)
in the offline experiment with six priors and five deferral costs,
or [check the finite-action theorem](proofs/README.md#when-does-report-compression-preserve-the-decision).

## Choose before the next observation

Run `uv run --locked gnn-models controlled decision` to compare expected
costs before the second reading. With the reference prior, action one
costs less. A shared logit range of about 0.115901 can bring the two
actions to a tie. At prior 1/15 the forecasts already coincide and every
shared preference preserves the tie. The [decision guide](docs/reference/catalog.md#which-action-costs-less-before-the-next-reading)
separates the observed cost, the two action costs and the generalized
objective and explains how to reproduce both cases.

### Can a randomized control beat both actions?

Run `uv run --locked gnn-models controlled mixture --span 1/10`.
At the default prior, mixing the two transitions equally before the next
reading gives a lower expected cost than either branch for **every**
shared preference change of this range. Increase the budget to one nat
and only some changes preserve the advantage. The [joint comparison](docs/reference/catalog.md#when-does-a-mixed-transition-beat-both-actions)
explains the role of the unobserved choice.

## Compare observation with intervention

With a prior of 1/17, both actions are possible in both states. Conditioning
on the selected action reverses the ranking of the two state forecasts.
Run the [selection example](docs/reference/catalog.md#was-the-action-chosen-or-set-externally)
and compare a state-independent choice. With the default choice mechanism,
the reversal occurs exactly between 1/19 and 1/15. The
[proof and sign table](proofs/README.md) explain why the endpoints differ.

```sh
uv run --locked gnn-models controlled policy --prior 1/17
uv run --locked gnn-models controlled policy --prior 1/17 --action-zero 1/2 1/2
```

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, their source revisions, and installation instructions.
