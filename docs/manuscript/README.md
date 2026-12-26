# Reproduce the reference corpus study

**Preprint** · [DOI 10.5281/zenodo.25644652](https://doi.org/10.5281/zenodo.25644652)

[Graphical abstracts](../graphical-abstracts.md) · [Abstract](00_abstract.md) · [Background](01_background.md) · [Methods](02_methods.md) · [Results](03_results.md) · [Limitations](04_discussion.md)

## Verify the science

Run `PYTHON=python3 ./run.sh check` from the repository root with Python 3.14 or 3.15. The study compares the [exact outcomes](../../evidence/study.json), [source inventory](../../evidence/upstream-corpus.json), variables and six generated figures. The tests also check the action contrast and its derivative at the tie.

To repeat source extraction, use the revision in the [catalog](../../src/gnn_models/data/catalog.json) for the public reader. Supply a Python environment with its parsing dependencies. Because the upstream history was rewritten, a fresh clone exposes the same tree as `f3645690ecc6defaabfa243ea64ecc8d9e16ac05` with tree `57daa7e93fc4fd6cee44d95a341434c5ae4c0a63`; `scripts/study.py --core` accepts a clean checkout at the catalog revision or that tree-identical successor. This revision and the rendering revision below serve separate purposes.

```sh
uv sync --locked
uv run python scripts/study.py --core /path/to/pinned-reader --reader /path/to/reader-python
```

Use `--write` only after reviewing intentional updates to the corpus, evidence, illustrations and captions.

## Render the paper

Point `CORE` to [Generalized Notation Notation at 2a464a6](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/tree/2a464a6c794cbd923497dcdfbdb3263a9961ea11) and `TEMPLATE_ROOT` to [docxology/template at c8f4a97](https://github.com/docxology/template/tree/c8f4a979978f103d7ab4631b6fc8a38dee36a34f). Follow the [native build guide](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/2a464a6c794cbd923497dcdfbdb3263a9961ea11/docs/development/research_papers.md#native-pdf-and-offline-html) for Pandoc, pandoc-crossref, XeLaTeX, BibTeX, librsvg, Poppler and the locked template environment. Use absolute paths and run from this repository’s root.

Install the [equation tools](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/2a464a6c794cbd923497dcdfbdb3263a9961ea11/docs/development/research_papers.md#number-the-same-equations-in-both-editions) once using the tested aii-publish revision in the guide. Set `AII_PUBLISH` to its absolute executable path. The builder checks that every labeled display has the same number in both editions. In `manifest.json`, `template.equation_pages` gives physical PDF pages including the cover.

```sh
export AII_PUBLISH="$HOME/gnn-equation-tools/.venv/bin/aii-publish"
export TEMPLATE_ROOT
export PAPER_PYTHON="$TEMPLATE_ROOT/.venv/bin/python"
export GNN_PAPER_TOOL="$CORE/scripts/research_paper.py"
./run.sh paper-check
./run.sh paper
```

The source check verifies captioned images and citations. The build creates `paper.pdf`, a self-contained `index.html` and `manifest.json` under `output/manuscript`. Inspect physical pages 1–5 for the cover and four individual figures in [configuration order](config.yaml). The contents should follow on page 6. Check the body, references and output hashes as well. The template uses static images in the PDF. The HTML embeds scalable SVGs and their descriptions.
