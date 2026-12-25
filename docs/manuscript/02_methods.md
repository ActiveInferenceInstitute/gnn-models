# Selecting contrasting models and preserving their identity

We froze the public source at one commit, which the catalog records as `ea5132424026d2d3659acff06abbc2eba990fb67`. The public history was rewritten on 24 December 2026. The same Git tree is now commit `f3645690ecc6defaabfa243ea64ecc8d9e16ac05`, so the source files are identical. We enumerated tracked Markdown files under the example-model directory, excluding files named README, INDEX, or AGENTS. This defines an auditable candidate set. We deliberately selected three cases spanning fully observable states, noisy latent-state inference, and multiple factors and modalities. Selection was purposive, so coverage here measures corpus inclusion and cannot estimate parser success in the full upstream population.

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

## From a measured reading to a prospective decision

A second reading is unavailable at action selection. To separate that
decision from the filtering comparison, we retain the first observation
$0$ and sum over the possible next readings. Our convention uses discrete
risk plus ambiguity [@daCosta2020]. We specify the future belief and
policy terms explicitly because the placement of preferences matters
when comparing expected and generalized objectives [@parr2019].

Let $A$ be the column-stochastic likelihood, $r_a$ the predicted state
law for action $a$, $y_a=A r_a$ and $P$ the initial state law. Define
$h_s=H(A_{\cdot s})$ in nats. Let $c_d$ denote the softmax of a vector
$d$ of outcome preference logits. The reference stores $d=0$. At the
exact first posterior, variational free energy equals the surprisal of
the observed reading. The one-step expected free energy uses the forecast.

$$
F_0=-\log (AP)_0,\qquad
G_a(d)=D_{\mathrm{KL}}(y_a\,\|\,c_d)+r_a^\top h .
$$ {#eq:meter-free-energies}

For this example choose policy weights $w=(2/3,1/3)$ and policy prior
$u=(1/2,1/2)$. They stay fixed when the state prior changes. For a trial
future state law $b_a$ define the future contribution $J_a$ and the
generalized objective $\mathcal F$ by

$$
J_a(b_a)=D_{\mathrm{KL}}(b_a\,\|\,r_a)
+D_{\mathrm{KL}}(Ab_a\,\|\,c_d)+b_a^\top h .
$$ {#eq:meter-future}

$$
\mathcal F(b)=F_0+D_{\mathrm{KL}}(w\,\|\,u)+\sum_a w_a J_a(b_a).
$$ {#eq:meter-generalized}

Substitution into [@eq:meter-future] gives $J_a(r_a)=G_a(d)$.
The first two terms in [@eq:meter-generalized] remain. Equality at
prediction establishes neither that $r_a$ minimizes $J_a$ nor that
the three functionals are interchangeable.

## A sharp threshold for a shared change in preferences

Write $g(d)=G_0(d)-G_1(d)$, $v=y_0-y_1$ and
$T=\tfrac12\sum_i |v_i|$. The softmax log normalizer in
[@eq:meter-free-energies] cancels between the actions. Subtracting
the smallest logit leaves the contrast unchanged because $\sum_i v_i=0$.

$$
g(d)=g(0)-v^\top d,\qquad
|g(d)-g(0)|\leq T(\max_i d_i-\min_i d_i).
$$ {#eq:shared-shift}

The positive and negative parts of $v$ each have mass $T$. For positive
$g(0)$ place the largest logit on all positive components of $v$ and
zero elsewhere. For negative $g(0)$ select the negative components.
Both constructions attain [@eq:shared-shift]. When $T>0$ the least
logit range that can produce a tie is therefore

$$
s_{\mathrm{tie}}=|g(0)|/T .
$$ {#eq:tie-span}

The tie is attained. Starting from a strict ranking, a strict reversal
requires a larger range. At the identical forecasts of this meter the
two actions have equal ambiguity as well. Thus all shared logits give a
tie and [@eq:tie-span] is undefined. Allowing each action its own
preference law removes the cancellation and changes the problem.

## When an observed action is evidence about the earlier state

With the action set externally, the first reading fixes the initial
posterior $x$. Now suppose an observer records a choice made with
known probabilities $e_i=P(a\mid S_0=i,o_0=0)$, while the observer
cannot see $S_0$. This is the distinction between conditioning on an
action and setting it by intervention [@pearl1995]. Assume that given
the state and action the transition and sensor laws are unchanged. Write $m_a=x e_0+(1-x)e_1$. When
$m_a>0$, the selected action changes the earlier posterior by

$$
x_a=\frac{x e_0}{m_a},\qquad
x_a-x=\frac{x(1-x)(e_0-e_1)}{m_a}.
$$ {#eq:action-selection}

By [@eq:action-selection] a state-independent choice leaves $x$ fixed.
An action that never occurs gives no conditional distribution. We
can still compute its externally set trajectory in the specified model.
Substitution into the two transitions gives the selected forecast gap

$$
q_0^{\mathrm{obs}}-q_1^{\mathrm{obs}}
=\frac{x_0+x_1}{2}-\frac{3}{10}.
$$ {#eq:selection-gap}

The fixed-action gap is $x-3/10$. The posterior probability of state
zero after any common second reading is strictly increasing in its
forecast. Opposite signs of these two gaps therefore reverse the
posterior ordering for every second reading in this model.
