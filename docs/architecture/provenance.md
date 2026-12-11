# Source, record and numerical reference

The source of truth for the notation is the pinned public GNN repository. The catalog bundles the original bytes and their upstream paths. It packages a record emitted by the upstream reader and a curated reference beside each model. Runtime installation has no scientific-library dependency.

Verification hashes the source and record separately, checks the source digest inside the parsed record and requires the core compliance gates. It checks factor and modality sizes using their semantic roles, thereby excluding bookkeeping variables such as the next-state placeholder. Flat cases also check the likelihood's column normalization and compute the stipulated observation update with exact rational arithmetic.

The reader revision belongs to the catalog release. A source-checkout invocation of the core can report a null installation commit. The full Git revision and blob comparison in the reproduction command bind the record to a known reader without editing its JSON. The source and reader revisions coincide in this release. A future change to either requires reviewing the changed source, regenerating the record, and requalifying every affected expectation.
