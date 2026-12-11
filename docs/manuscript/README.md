# Reproduce the reference corpus study

Read the [abstract](00_abstract.md), [background](01_background.md), [methods](02_methods.md), [results](03_results.md), and [limitations](04_discussion.md). [Exact outcomes](../../evidence/study.json) and the [corpus inventory](../../evidence/upstream-corpus.json) are committed. The figure is regenerated from the exact posterior rows.

```sh
uv sync --locked
uv run ./run.sh check
uv run python scripts/study.py --core /path/to/pinned-public-gnn --reader /path/to/core-reader-python
GNN_PAPER_TOOL=/path/to/current-public-gnn/scripts/research_paper.py ./run.sh paper
```

Use the source revision in the catalog for the independent reader. The reader needs its normal parsing dependencies and a supported Python, and may reside in a separate environment. The rendering helper is supplied by a later public core revision. It uses PyYAML, Pandoc, Inkscape and XeLaTeX on Linux. Set `PAPER_PYTHON` to a Python environment with PyYAML installed when necessary. The build produces `output/manuscript/paper.pdf`, `index.html`, and a manifest of input and output hashes. The default study invocation checks generated evidence without changing it. Use `--write` deliberately when qualifying a reviewed corpus change.
