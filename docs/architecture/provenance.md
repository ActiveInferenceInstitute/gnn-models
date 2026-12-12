# Source, record and numerical reference

The source of truth for the notation is the pinned public GNN repository. The catalog bundles the original bytes and their upstream paths. It packages a record emitted by the upstream reader and a curated reference beside each model. Runtime installation has no scientific-library dependency.

Verification hashes the source and record separately, checks the source digest inside the parsed record and requires the core compliance gates. It checks factor and modality sizes using their semantic roles, thereby excluding bookkeeping variables such as the next-state placeholder. Flat cases also check the likelihood's column normalization and compute the stipulated observation update with exact rational arithmetic.

The reader revision belongs to the catalog release. A source-checkout invocation of the core can report a null installation commit. The full Git revision and blob comparison in the reproduction command bind the record to a known reader without editing its JSON. The source and reader revisions coincide in this release. A future change to either requires reviewing the changed source, regenerating the record, and requalifying every affected expectation.

The v6 extractor reports its package version as `unknown` in a bare checkout and `6.0.0` in an installed wheel. The live comparison accepts those two representations when the top-level reader versions match. It compares the remaining extraction fields exactly. Both original records remain available for inspection.

The controlled fixture is original to the Active Inference Institute. Its record
was emitted by the installed public v6.0.0 reader at
574a43ed25670d52e1e6c0a8418ab25cb2f47041. The rational reference separately
transcribes the source probabilities and sums joint latent-state paths.
Verification compares those parameters with the core extraction before
checking the posterior under each action. See [attribution](../../NOTICE) for
the license and upstream credit.
