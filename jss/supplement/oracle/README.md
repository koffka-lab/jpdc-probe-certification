# Exact small-instance stopping benchmark

Run `python3 oracle.py` from this directory. Python 3.9 or newer suffices.
The script uses only the standard library. It recomputes `oracle.csv` and
checks exact identities before writing the file. Run without Python's
optimization flag because the checks use assertions. The output contains
42 rows covering two designs, three budgets per design and seven policies.
There are no random seeds, fitted parameters or Monte Carlo intervals.

## Decision problem

Each trial selects one of two independent Bernoulli streams. The initial
record is fixed and contains no failures. The two designs use the following
initial sample counts, unit prices, risk weights and failure probabilities.

| Design | Initial counts | Prices | Weights | Failure probabilities | Additional budget |
|---|---|---|---|---|---|
| A | 6, 6 | 1, 2 | .50, .50 | .05, .10 | 22, 28, 36 |
| B | 7, 6 | 2, 3 | .40, .60 | .15, .05 | 35, 44, 56 |

A state comprises the two counts, two failure counts, two retained upper
endpoints and the unspent integer budget. At every state, even at budget
exhaustion, the procedure first checks whether the weighted sum of retained
upper endpoints is at most 0.35. Qualification pays 100 units, fallback
pays zero and each new test incurs its price. The value is 100 times the
probability of qualification minus expected additional cost. Historical
records, computation and renewal carry no further charge in this benchmark.

All values condition on the initial record. Error allocation for the
confidence sequences pertains to sampling from the beginning of each
stream. Conditioning here does not assert a conditional coverage guarantee.
The synthetic instances illustrate a finite decision problem. They give
neither a frequency estimate for real workloads nor a model of hardware
time or a bound for stochastic test prices.

## Seven policies

The common schedule chooses the affordable action with smallest count
squared times price divided by risk weight. Action zero wins ties. All
policies stop when the gate passes or no further test fits.

* `none` makes no other stopping decision.
* `zero_margin` computes each action's minimum extra count assuming no
  further failures and giving the other action a zero upper endpoint. It
  stops if the two minimum counts would exceed the budget when priced.
* `budget_margin` strengthens that test by giving the other action its
  best endpoint after spending the entire residual budget on that action
  without new failures. The two independent calculations can rely on
  incompatible uses of the same budget.
* `joint` stops when no affordable pair of additional counts can pass
  even if every further observation succeeds. For each count on action
  zero it suffices to check the largest affordable count on action one
  because the retained endpoints never increase with elapsed samples.
* `schedule` makes the same check only for the prescribed order. It can
  simulate the remainder assuming all successes because that order
  depends on counts and funds alone. Its dominance need not extend to an
  outcome-dependent allocation order.
* `fixed_oracle` knows the failure probabilities and optimizes expected
  net reward by choosing between fallback and the next scheduled test.
* `oracle` knows the probabilities and chooses among fallback and all
  affordable tests. A value tie favors fallback and then action zero.
  Optimality applies to this payoff, gate and set of allowed actions.

## Integer checks

For n observations with f failures and g = n - f successes, the Jeffreys
mixture likelihood of the observed sequence is

    M = choose(2f,f) choose(2g,g) / (4^n choose(n,f)).

The raw upper endpoint is the largest q in [0,1] satisfying
q^f (1-q)^g >= M/40. The retained upper endpoint is the minimum across
all past prefixes. Integer bisection encloses each raw endpoint within
a cell of width 2^-80. The script applies minimum operations to lower
grid points and checks both ends of the enclosing interval whenever a
decision is required. It fails if a gate decision could depend on unresolved
precision. Fixed-count monotonicity in failures is verified on every row
of the finite endpoint table. The root joint test is checked against a
full search over affordable pairs for each residual budget.

Each state with remaining budget b stores qualification probability and
expected future cost as integers over the common denominator 20^b.
Both failure probabilities are integer multiples of 1/20 and each action
costs at least one unit, so induction preserves this representation.
Only the three displayed decimal columns are rounded. The last three
columns of the CSV allow exact recovery. The states column counts distinct
memoized decision states visited by each reported implementation. It
does not measure running time.

The script asserts that all five non-oracle policies qualify with exactly
the same probability, that their costs decrease weakly in the order above
and that the two oracle values respect their nested action sets. It
recomputes the adaptive oracle both with and without joint pruning for
every case and checks exact equality of the resulting costs and probabilities.

## Interpretation

Joint screening reduced expected expenditure by 2.17% to 23.84% against
the budget-aware marginal screen. A deterministic order permits a stronger
test. Looking ahead along that order saved additional expenditure in five
of six cases and matched the fixed-order oracle's value in five. In B at
budget 56 the fixed-order oracle sacrificed about 2.97 percentage points
of qualification probability to gain about 0.12 units in net value. This
illustrates why preserving all attainable qualifications is a different
objective from maximizing the expected reward from a known outcome law.

The accompanying `oracle.tex` contains the recurrence, the order-specific
comparison and the rounded table.
