# Catalog and command reference

| Command | Standard output |
| --- | --- |
| `gnn-models list` | Versioned catalog with the upstream origin, source revision, licensing, asset digests, scientific reference, and limitations |
| `gnn-models show ID` | Catalog entry for the exact ID |
| `gnn-models source ID` | Validated original Markdown bytes |
| `gnn-models record ID` | Original serialized public model record |
| `gnn-models verify [ID]` | JSON list of checked reference results |

Unknown IDs, inconsistent records, and integrity failures exit 1 and produce diagnostics on standard error. CLI usage errors exit 2. Both exports verify the source-to-record binding and scientific expectation before emitting bytes. IDs remain stable across catalog releases. Compare the catalog revision and source SHA when reproducing an experiment.

Rational probabilities are serialized as strings. State and observation indices are zero based and follow source order. Absolute tolerance is zero for the catalog's rational reference. A scientific runtime should declare its floating-point tolerance and return its entire posterior in this order.

## Controlled reference

The list command exports the exact packaged catalog bytes. The manifest's
release field describes the legacy data release. The installed package version
is available through Python distribution metadata.

Use gnn-models controlled with source, record, or reference to export the
corresponding bytes. The gnn-models controlled verify command verifies all
three assets. The controlled case has its own gnn-controlled-reference/v1
identity, with an explicit reader revision, source and record hashes,
transition axes, and rational filtered posteriors. The archived catalog and its
three input identities retain their exact byte bindings.
