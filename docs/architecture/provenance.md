# Source, record and numerical reference

The source of truth for the notation is the pinned public GNN repository. The catalog bundles the original bytes and their upstream paths. It packages a record emitted by the upstream reader and a curated reference beside each model. Runtime installation has no scientific-library dependency.

Verification hashes the source and record separately, checks the source digest inside the parsed record and requires the core compliance gates. It checks factor and modality sizes using their semantic roles, thereby excluding bookkeeping variables such as the next-state placeholder. Flat cases also check the likelihood's column normalization and compute the stipulated observation update with exact rational arithmetic.

The reader revision belongs to the catalog release. A source-checkout invocation of the core can report a null installation commit. The full Git revision and blob comparison in the reproduction command bind the record to a known reader without editing its JSON. The source and reader revisions coincide in this release. A future change to either requires reviewing the changed source, regenerating the record, and requalifying every affected expectation.

The catalog's source revision is `ea5132424026d2d3659acff06abbc2eba990fb67`. After the upstream history was rewritten, the same tree is reachable as successor commit `f3645690ecc6defaabfa243ea64ecc8d9e16ac05` with tree `57daa7e93fc4fd6cee44d95a341434c5ae4c0a63`. `scripts/study.py --core` accepts a clean checkout at either the catalog revision or that tree-identical successor.

The v6 extractor reports its package version as `unknown` in a bare checkout and `6.0.0` in an installed wheel. The live comparison accepts those two representations when the top-level reader versions match. It compares the remaining extraction fields exactly. Both original records remain available for inspection.

The controlled fixture is original to the Active Inference Institute. Its record
was emitted by the installed public v6.0.0 reader; the bundled record and
reference carry the historical pre-rewrite revision
`574a43ed25670d52e1e6c0a8418ab25cb2f47041`. The upstream history was rewritten,
and the current v6.0.0 tag commit is
`fe5f9cc0d717e71e3855e0029843da4cc98ef3d4`, which has the same tree
`8002c19e6672d933bc0dd0cedc7ea41077b86c10`. Verification compares the recorded
revision with the reference without editing either JSON. The rational
reference separately transcribes the source probabilities and sums joint
latent-state paths. Verification compares those parameters with the core
extraction before checking the posterior under each action. See
[attribution](../../NOTICE) for the license and upstream credit.
