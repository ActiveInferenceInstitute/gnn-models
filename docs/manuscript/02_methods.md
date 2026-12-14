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

## Varying the prior

For a sensitivity analysis we held the likelihood and both transitions fixed.
Write $p$ for the initial probability of state zero. After reading zero,
Bayes' rule gives $x=6p/(1+5p)$. The two actions predict state zero with
probabilities $q_0=2/5+x/2$ and $q_1=7/10-x/2$. A second reading with
likelihoods $u,v>0$ in state order gives state one probability

$$
f(q)=\frac{v(1-q)}{u q+v(1-q)}.
$$ {#eq:posterior-from-prior}

Applying [@eq:posterior-from-prior] to the two predictions and subtracting gives

$$
f(q_1)-f(q_0)=
\frac{uv(x-3/10)}{[u q_0+v(1-q_0)][u q_1+v(1-q_1)]}.
$$ {#eq:control-contrast}

The denominator in [@eq:control-contrast] stays positive. All three readings therefore give the same
crossing, at $x=3/10$ or $p=1/15$. We compared the sequential calculation
with enumeration of all latent paths at each prior $i/120$ for integer
$i$ from zero through 120. This grid includes the exact tie and both
endpoints. All calculations used rational arithmetic.

## How rapidly does the contrast change?

A shared crossing leaves a second question. Does changing the prior
by a small amount move each contrast equally? Define
$Z_a=u q_a+v(1-q_a)$ and $\Delta(p)=f(q_1)-f(q_0)$ for a fixed second
reading. Because $f'(q)=-uv/[u q+v(1-q)]^2$ and the two predictions
move at rates $q'_0=3/(1+5p)^2$ and $q'_1=-q'_0$, the chain rule gives

$$
\Delta'(p)=\frac{3uv}{(1+5p)^2}
\left(\frac{1}{Z_0^2}+\frac{1}{Z_1^2}\right)>0.
$$ {#eq:prior-sensitivity-derivative}

This proves strict increase over the entire prior interval, including
the gaps between the plotted points. At the crossing both predictions
equal $11/20$, so the slope simplifies to
$(27/8)uv/[(11u+9v)/20]^2$.

We checked each slope a second way. For each action we summed the
joint masses of both readings and each terminal state separately for
each possible starting state. Mixing those masses with weights $p$
and $1-p$ gives an affine numerator and denominator for the posterior.
We differentiated their ratio directly, then subtracted the two rates.

The positive sign in [@eq:prior-sensitivity-derivative] rules out a second crossing for a fixed reading. The magnitudes still depend on the likelihoods.
