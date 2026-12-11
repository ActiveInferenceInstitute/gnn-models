# GNN reader compatibility

[Generalized Notation Notation](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation) defines the scientific notation. The [importer pin](gnn-pin.json) names the tagged v6.0.0 reader used for baseline conformance. The [catalog](../src/gnn_models/data/catalog.json) separately pins the later public revision supplying the exact example bytes and the study records.

```sh
python -m gnn.importers check --repo . --require-pointer --typecheck --expected-tag v6.0.0 --expected-commit 574a43ed25670d52e1e6c0a8418ab25cb2f47041
```
