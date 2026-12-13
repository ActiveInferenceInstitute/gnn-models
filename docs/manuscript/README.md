# Reproduce the reference corpus study

[Graphical abstracts](../graphical-abstracts.md) · [Abstract](00_abstract.md) · [Background](01_background.md) · [Methods](02_methods.md) · [Results](03_results.md) · [Limitations](04_discussion.md)

## Verify the science

Run `PYTHON=python3 ./run.sh check` from the repository root with Python 3.14 or later. The study compares the [exact outcomes](../../evidence/study.json), [source inventory](../../evidence/upstream-corpus.json), variables and six generated figures. The tests also check the action contrast and its derivative at the tie.

To repeat source extraction, use the revision in the [catalog](../../src/gnn_models/data/catalog.json) for the public reader. Supply a Python environment with its parsing dependencies. This revision and the rendering revision below serve separate purposes.

```sh
uv sync --locked
uv run python scripts/study.py --core /path/to/pinned-reader --reader /path/to/reader-python
```

Use `--write` only after reviewing intentional updates to the corpus, evidence, illustrations and captions.

## Render the paper

Point `CORE` to [Generalized Notation Notation at bd29707](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/tree/bd2970717996472c6441e9820c46907179e57af1) and `TEMPLATE_ROOT` to [docxology/template at c8f4a97](https://github.com/docxology/template/tree/c8f4a979978f103d7ab4631b6fc8a38dee36a34f). Follow the [native build guide](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/bd2970717996472c6441e9820c46907179e57af1/docs/development/research_papers.md#native-pdf-and-offline-html) for Pandoc, pandoc-crossref, XeLaTeX, BibTeX, librsvg, Poppler and the locked template environment. Use absolute paths and run from this repository’s root.

```sh
export TEMPLATE_ROOT
export PAPER_PYTHON="$TEMPLATE_ROOT/.venv/bin/python"
export GNN_PAPER_TOOL="$CORE/scripts/research_paper.py"
./run.sh paper-check
./run.sh paper
```

The source check verifies captioned images and citations. The build creates `paper.pdf`, a self-contained `index.html` and `manifest.json` under `output/manuscript`. Inspect physical pages 1–5 for the cover and four individual figures in [configuration order](config.yaml). The contents should follow on page 6. Check the body, references and output hashes as well. The template uses static images in the PDF. The HTML embeds scalable SVGs and their descriptions.
