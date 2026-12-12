# Reproduced observation updates and preserved factor structure

The selected files represent {{FRACTION}} of the {{CANDIDATES}} candidates at the pinned revision. Each selected file passed the core syntax and type-check gates and its packaged record matched the corresponding source hash. A separate core invocation reproduced every compared field. The census lists all candidate paths, including files in continuous, multiagent, and hierarchical directories outside the selected subset.

| Model and input | Independently specified expectation | Outcome |
| --- | --- | --- |
| Simple MDP, third observation | Four equiprobable states with an identity likelihood | Posterior concentrated on the third state |
| Two-state bistable, first observation | Uniform prior with 80% observation accuracy | Posterior in source order was {{BISTABLE}} |
| Factorized posterior | Separate location and goal factors, and two observation modalities | State sizes 4 and 2, observation sizes 3 and 2 |

![Posterior mass by state after one observation. The four bars for the fully observable case show that only state index 2 retains mass. The two bars for the noisy case preserve uncertainty about the unobserved state. Printed fractions are the exact values used by the verification program.](figures/observation.svg)

The negative controls attempted a flat update on a multifactor record, selected an out-of-range observation, and supplied an observation with zero predictive probability. Each produced a distinct diagnostic and no posterior. Separate integrity tests altered the model bytes and then altered the catalog hash to match them. The second alteration exposed the independent check against the source digest retained in the core record.

The controlled fixture sits outside the archived corpus census. Both actions
give first posterior $(2/3,1/3)$ after reading zero. After reading two, action
zero gives $(11/39,28/39)$ and action one gives $(11/144,133/144)$. The different
results provide a check on action selection and transition axes.
