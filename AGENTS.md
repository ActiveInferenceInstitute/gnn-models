# Working on gnn-models

Start with the [README](README.md) for the public commands and the
[catalog reference](docs/reference/catalog.md) for the data contract.
Follow a local `SKILL.md` for task routing if a subpackage supplies one.

## Check a change

Run these commands from the repository root with Python 3.14 or later.
The local **check** run at the proposed commit supplies merge evidence
while organization hosted CI is unavailable. Retain its output with the
commit ID. A clean run executes the unit tests and checks the study.

```sh
PYTHON=python3 ./run.sh check
```

For manuscript changes, also check the inputs. Point `GNN_PAPER_TOOL` at
the public core rendering script and set `PAPER_PYTHON` to an interpreter
with PyYAML. Use the [manuscript guide](docs/manuscript/README.md) for the
Linux rendering prerequisites.

```sh
export GNN_PAPER_TOOL=/path/to/Generalized_Notation_Notation/scripts/research_paper.py
PYTHON=python3 ./run.sh paper-check
PYTHON=python3 ./run.sh paper
```

`paper-check` validates the paper sources. `paper` builds the PDF, HTML and
hash manifest under `output/manuscript/`. Neither runs the catalog tests.

## Preserve reproducibility

- Keep the package and bundled data in [src/gnn_models](src/gnn_models)
  usable offline. Add tests in [tests](tests) for changed behavior and
  rejection cases. Keep the [reference](docs/reference) and
  [manuscript](docs/manuscript) consistent with the results.
- Preserve the baseline parser tag, commit and input list in the
  [importer pin](.github/gnn-pin.json). The [compatibility guide](.github/GNN.md)
  gives its conformance command. The [catalog](src/gnn_models/data/catalog.json)
  pins a **different** revision for model bytes and records. Use the latter
  for independent extraction with `scripts/study.py --core`.
- [scripts/study.py](scripts/study.py) compares the [evidence](evidence)
  and posterior figure by default. Inspect a corpus change against its
  pinned source before using `--write`. Review all generated differences
  and rerun the checks. Preserve attribution in [NOTICE](NOTICE).
