# GNN reader compatibility

[Generalized Notation Notation](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation) defines the scientific notation. The [importer pin](gnn-pin.json) names the current v6.0.0 tag commit `fe5f9cc0d717e71e3855e0029843da4cc98ef3d4` used for baseline conformance. The controlled record and reference carry the historical pre-rewrite revision `574a43ed25670d52e1e6c0a8418ab25cb2f47041` from before the upstream history rewrite; both commits have the same tree `8002c19e6672d933bc0dd0cedc7ea41077b86c10`. The [catalog](../src/gnn_models/data/catalog.json) separately pins source revision `ea5132424026d2d3659acff06abbc2eba990fb67`, now exposed as tree-identical successor `f3645690ecc6defaabfa243ea64ecc8d9e16ac05` with tree `57daa7e93fc4fd6cee44d95a341434c5ae4c0a63`; `scripts/study.py --core` accepts a clean checkout at either revision.

For conformance, obtain the locked reader environment from a checkout of the pinned `v6.0.0` tag using the upstream [development setup](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4/docs/development/README.md) (`uv sync --frozen --extra dev --python 3.14`), then run the check from this repository with that environment's Python.

```sh
python -m gnn.importers check --repo . --require-pointer --typecheck --expected-tag v6.0.0 --expected-commit fe5f9cc0d717e71e3855e0029843da4cc98ef3d4
```
