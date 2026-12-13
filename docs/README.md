# Using the model catalog

| Goal | Start here |
| --- | --- |
| Read and verify the cover and four graphical abstracts | [Illustrated guide](graphical-abstracts.md) |
| Select a model and hand its bytes to a reader or engine | [Walkthrough](tutorials/select-a-model.md) |
| Check command output, scientific scope and failure behavior | [Command reference](reference/catalog.md) |
| Understand the source, record and expectation boundary | [Architecture](architecture/provenance.md) |
| Reproduce the census, controls, figure and paper | [Manuscript](manuscript/README.md) |

## How can two readers verify they used the same model?

Choose a named model in the [corpus method](manuscript/02_methods.md). Record its
document identity and expected observable before opening the
[reference results](manuscript/03_results.md). If the observable changes, compare the
document digest first, then the parser and execution environment.
