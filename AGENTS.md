# Working on gnn-models

Start with the [README](README.md) for the public commands and the
[catalog reference](docs/reference/catalog.md) for the data contract.
Follow a local `SKILL.md` for task routing if a subpackage supplies one.

## Check a change

Run these commands from the repository root with Python 3.14 or 3.15.
Use the local **check** run on the exact proposed commit as the default
merge gate. Retain its output, Python version and commit SHA with the
review. A clean run executes the unit tests and checks the study.
Use an ordinary writable checkout. Tamper tests copy the packaged data
into a temporary directory and change the copies. A read-only source
archive can propagate its permissions and cause a spurious failure.

```sh
PYTHON=python3 ./run.sh check
```

For manuscript changes, also check the inputs. Use the pinned core and
template revisions and export the environment variables from the
[manuscript guide](docs/manuscript/README.md#render-the-paper).

```sh
./run.sh paper-check
./run.sh paper
```

Both commands use `PAPER_PYTHON` when nonempty, otherwise `PYTHON`
(or `python3` by default). `paper-check` validates the paper sources.
`paper` builds the PDF, HTML and hash manifest under `output/manuscript/`.
Neither runs the catalog tests.

## Check the scientific boundary

- For an export change, run the [noisy observation walkthrough](docs/tutorials/select-a-model.md).
  Compare the exact source and record bytes as well as the posterior.
  [Catalog tests](tests/test_catalog.py) cover the command contract.
- For a controlled transition, check both the default prior and the tie at
  `1/15`. The [sensitivity tests](tests/test_sensitivity.py) exercise how
  the comparison changes with the prior. Keep the observation sequence
  fixed when comparing actions.
- For [policy conditioning](tests/test_policy.py), compare both trajectories
  against full joint path sums, including impossible selections, a
  state-independent policy and the sign reversal at prior 1/17.
  Recheck both ties and the [Lean proof](proofs/README.md) when changing
  the meter probabilities or default selection mechanism.
- When changing [report decisions](docs/reference/reports.md), check the
  [offline grid](tests/test_explorer.py) and inspect the page at phone and
  desktop widths. Check the default 0 and 3/400 changes, the 1/15 tie,
  free deferral, and reset. Regenerate the [Coq inputs](scripts/check_reports.py)
  and [check the integer certificates](proofs/README.md#replay-the-independent-proof-and-model-checks)
  after any change to the joint loss tables or groupings.
  Keep generated pages under ignored `output/`.
- For a figure, match the numerical labels and marks to the underlying
  records using the [plate checks](tests/test_plates.py). Preserve the
  distinction between a calculated expectation and an engine receipt.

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
  and all manuscript figures by default. Inspect a corpus change against its
  pinned source before using `--write`. Review all generated differences
  and rerun the checks. Preserve attribution in [NOTICE](NOTICE).

## Read the Institute readiness results

The catalog and its command-line tools export local data and check the reference study. A catalog check cannot certify downstream inference.

The [readiness manifest](.aii/readiness.json) declares the Python library
tier because the package does not operate a persistent HTTP service.
Its baseline identifies the default commit examined before adoption.
Keep the local commands above as the project checks. Record the candidate
commit, interpreter, command, exit status, executed tests and skips together.
A missing hosted check stays missing in the Institute report. The manifest
grants no waivers and publishes no status.
