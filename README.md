# gnn-models

Select a Generalized Notation Notation model by stable ID, export the original Markdown or its public core model record, and check a stated scientific expectation. The three included cases cover a fully observable process, noisy binary observations, and a factorized model. Installation includes the examples and their records. The catalog works offline with the Python standard library.

```sh
uv sync --locked
uv run gnn-models list
uv run gnn-models verify two_state_bistable
uv run gnn-models record two_state_bistable > model.record.json
```

[Documentation](docs/README.md) · [Methods manuscript](docs/manuscript/README.md) · [Attribution](NOTICE)

The package also includes an independent two-observation reference. The first
posterior is identical for both actions. The next posterior depends on the
chosen transition.

    gnn-models controlled verify
    gnn-models controlled source > controlled.gnn.md
    gnn-models controlled record > controlled.record.json
    gnn-models controlled reference > controlled-reference.json
