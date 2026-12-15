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

## Where the two actions exchange order

For the original prior $p=1/4$, action one yields the greater probability
of state one at each possible second reading. Below $p=1/15$ the comparison
reverses. At the crossing the actions have identical predictions. All 363
paired comparisons agreed exactly with latent-path enumeration.

| Second reading | State one after action zero | State one after action one | Difference |
| --- | ---: | ---: | ---: |
| 0 | 2/35 | 19/85 | 99/595 |
| 1 | 8/41 | 38/71 | 990/2911 |
| 2 | 28/39 | 133/144 | 385/1872 |

Each row conditions on the same pair of readings under both actions.
The readings themselves can have different probabilities under the two
actions. The comparison alone supplies no preference or optimal policy.

## Equal crossing, different sensitivity

At the crossing the derivatives of the three contrasts are $36/25$,
$900/289$ and $4725/2738$ in reading order. For a one percentage point
increase in the prior probability of state zero, the tangent lines
therefore predict increases of about 1.44, 3.11 and 1.73 percentage
points in the respective contrasts. These are local linear
approximations. The steepest curve near the tie corresponds to
reading one, even though all three curves change sign together.

## How far the preferences can move before the decision changes

At prior $1/4$, reading zero has mass $9/40$ and leaves posterior
probability $2/3$ on state zero. Thus $F_0=1.491655$ nats to six
decimal places. The predicted probabilities of state zero are $11/15$
and $11/30$. With neutral preferences [@eq:meter-free-energies] gives
$0.910489$ and $0.884991$ nats. Minimizing the prospective cost selects
action one before any second reading arrives.

At prediction the generalized objective is $2.450277$ nats. Substituting
a uniform future state law in [@eq:meter-future] gives $0.990775$ and
$0.904850$ nats. This changes both future contributions while preserving
the first observation and the policy weights.

Substituting the forecast distance $11/50$ in [@eq:tie-span]
gives a tie at a logit range of about $0.115901$. Raising the logits
of readings zero and one together by this amount, relative to reading
two, removes the advantage of action one. Increasing that shift by
ten percent favors action zero. At prior $1/15$ the forecast distance
vanishes. These two ties have different causes and respond differently
to a further change of preferences.

## A change of sign from action selection alone

Let the probabilities of choosing action zero in states zero and one
be $3/4$ and $1/4$. At the reference prior $1/4$, the first reading
gives $x=2/3$. Observing action zero increases this to $6/7$ by
[@eq:action-selection]. After reading two, the probability of state
zero is $29/71$ for the selected action and $11/39$ for the externally
set action.

At prior $1/17$ the ordering itself changes. The externally set gap
in predicted state zero probabilities is $-3/110$. The selected
posteriors are $9/17$ and $1/9$, so [@eq:selection-gap] gives
$31/1530>0$. Each action has positive probability in each state.
Thus the reversal does not require missing support. It follows from
comparing different state mixtures. Inferring an intervention from
observational records requires additional assumptions about selection.

## Which prior mixtures reverse the ordering?

The first reading multiplies the state odds by six. Observing action
zero then multiplies them by three, while observing action one divides
them by three. Thus the two selected state probabilities are
$18p/(1+17p)$ and $2p/(1+p)$. Substitution into [@eq:selection-gap]
gives the following forecast differences, taking action zero minus
action one in both comparisons.

$$
g_{\mathrm{set}}=\frac{3(15p-1)}{10(1+5p)},\qquad
g_{\mathrm{obs}}=\frac{(19p-1)(11p+3)}{10(1+17p)(1+p)}.
$$ {#eq:selection-window}

All denominators in [@eq:selection-window] are positive. The observed
forecasts tie at $1/19$ and the imposed forecasts tie at $1/15$.
The orders disagree exactly on the open interval between these priors.
A common next reading preserves both orders because its two likelihoods
are positive. The interval depends on how the action was selected.
It concerns probabilities alone. Comparing expected free energies also
requires specifying preferences and accounting for ambiguity.
