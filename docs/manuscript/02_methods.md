# Selecting contrasting models and preserving their identity

We froze the public source at commit `ea5132424026d2d3659acff06abbc2eba990fb67`. We enumerated tracked Markdown files under the example-model directory, excluding files named README, INDEX, or AGENTS. This defines an auditable candidate set. We deliberately selected three cases spanning fully observable states, noisy latent-state inference, and multiple factors and modalities. Selection was purposive, so coverage here measures corpus inclusion and cannot estimate parser success in the full upstream population.

For each selected case we kept the Git blob unchanged, recorded its path, license and SHA-256, and invoked the public model reader in a separate process. The packaged record retains its own source digest and the upstream syntax and type-check results. The verification program rejects a changed source, a changed record, or a record with a mismatched source identity. A live-reader experiment repeats extraction from the same Git blobs and compares the parsed structure, validation, model kinds, dimensions and numerical fields with the retained records.

For a single observation $o$, likelihood $A_{os}$, and initial state prior $D_s$, we calculated $q_s=A_{os}D_s/\sum_j A_{oj}D_j$. Decimal weights were converted to rational numbers before multiplication. We required nonnegative probabilities, a normalized prior, unit column sums, and a nonzero denominator. These cases exercise one observation update. They do not use the transition tensor or select a policy. For the factorized case we instead read the sizes of the declared state factors and observation modalities, excluding bookkeeping variables by role.

We added a separately bound reference with two states, three readings and two
possible actions. For the second observation, we enumerated the joint paths
through the previous and next states and summed the weights ending in each
next state. Each path weight multiplies the initial prior, first likelihood,
selected transition and second likelihood. This sums over the earlier state
without updating the reported first posterior.
