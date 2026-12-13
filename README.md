# gnn-models

Select a Generalized Notation Notation model by stable ID, export the original Markdown or its public core model record, and check a stated scientific expectation. The three included cases cover a fully observable process, noisy binary observations, and a factorized model. Installation includes the examples and their records. The catalog works offline with the Python standard library.

## Install a release

Use Python 3.14 or 3.15 on Linux and an authenticated GitHub CLI with access
to [the repository releases](https://github.com/ActiveInferenceInstitute/gnn-models/releases).
These commands select the latest published release. You can set the tag to
any published release listed for the repository. The checkout instructions
below are available before the first release.

```sh
repo=ActiveInferenceInstitute/gnn-models
tag="$(gh release view --repo "$repo" --json tagName --jq .tagName)"
downloads="$(mktemp -d)"
gh release download "$tag" --repo "$repo" --pattern 'gnn_models-*-py3-none-any.whl' --dir "$downloads"
uv tool install --python 3.14 --no-index "$downloads"/gnn_models-*-py3-none-any.whl
```

## Run from a source checkout

```sh
uv sync --locked
uv run gnn-models list
uv run gnn-models verify two_state_bistable
uv run gnn-models record two_state_bistable > model.record.json
```

[Documentation](docs/README.md) · [Graphical abstracts](docs/graphical-abstracts.md) · [Methods manuscript](docs/manuscript/README.md) · [Citation](CITATION.cff) · [Attribution](NOTICE)

The package also includes an independent two-observation reference. The first
posterior is identical for both actions. The next posterior depends on the
chosen transition.

    gnn-models controlled verify
    gnn-models controlled source > controlled.gnn.md
    gnn-models controlled record > controlled.record.json
    gnn-models controlled reference > controlled-reference.json

Use `gnn-models controlled compare` to compare actions for each possible
second observation. Try `--prior 1/15` to make both predictions coincide.
The [command reference](docs/reference/catalog.md#compare-the-actions-under-another-prior)
defines the sign of the comparison and links to its derivation.

[Contributing](https://github.com/ActiveInferenceInstitute/.github/blob/main/CONTRIBUTING.md) · [Security policy](https://github.com/ActiveInferenceInstitute/.github/blob/main/SECURITY.md)

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, their source revisions, and installation instructions.
