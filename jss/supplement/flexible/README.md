# Exact interleaving benchmark

From this directory run Python 3.9 or newer on CPU. There are no external dependencies.

~~~sh
python -B study.py --check
python -B witness.py --check
~~~

Omit `--check` to regenerate CSVs. PLAN.md records the initial design, with a local checksum in PLAN.sha256. The checksum verifies file consistency only. The 40 cells are deterministic and unweighted. There are no Monte Carlo standard errors.

## Interpretation and validity

A call first commits either to routing or to one specific endpoint. Under routing a fresh label is drawn independently from the traffic mixture, then a new failure indicator is drawn conditionally on its label. Targeted observations update only the corresponding local test. Each call costs one unit. The hypotheses and data acquisition rules remain fixed. Oracle probabilities affect action selection only. Any strategy has the same information as a strategy that samples from independent fresh random numbers conditional on the current action. For each local stream, its next failure probability given all previous labels and observations and its newly selected label remains p_i. For the pooled subsequence, conditional on the history just before a routing commitment, the next failure probability remains the deployment average. Optional skipping preserves the individual test martingales in their own observation times. A union bound gives familywise error at most .05 over the original random experiment. This argument requires independence of future labels and no selection after disclosure of a routed label.

The historical observations already entered their respective tests. We condition on particular histories to evaluate the future return of policies, with no reset or historical charge. The .05 error guarantee is unconditional over histories. In particular a large conditional qualification probability under an unsafe parameter does not estimate the unconditional false-approval frequency. The net objective rewards qualification equally under every fixed law, including the two ineligible cases. It prices issuance of the evidence certificate, without valuing actual deployment safety. A utility that only rewards true approvals would allow an omniscient controller to abandon immediately under those laws.

## Computation

For an unresolved gate with n observations and f failures, q the limit and a its error allocation, certify when f < nq and the Jeffreys integrated likelihood times a is at least q^f (1-q)^(n-f). The integrated likelihood for a particular sequence equals (2f)!(2n-2f)! divided by 4^n f! (n-f)! n!. Only count and failure pairs plus irreversible pass flags are needed. study.py validates the factorial expression against sequential predictive updates. A threshold crossing absorbs that test. Check the pool only at multiples of h in its own observation count.

If the pool requires dP future routed successes and the two local tests dA and dB future successes, max(dP,dA+dB) is an optimistic lower bound on remaining calls. It assumes all future outcomes favourable and every desired route label possible. All policies stop when this exceeds the remaining allowance. This screening never uses future labels. Practical controls and action tie rules are in PLAN.md. The Bellman search retains pooled calls even after passing the pool. Directed tests of already passed labels are omitted because they consume a call and leave the entire state unchanged.

The backward recursion uses integer numerators with common denominator 10000^r for r remaining calls. An independent forward event enumeration under each selected policy uses fractions and checks mass conservation, success and expected charges. The verifier compares all exact values and tests policy containment. Additional calls exclude the common warm history.

* values.csv contains all policies with exact fractions, rounded values and expected number of targeted calls before the pooled pass. The policy suffix power maximizes qualification probability. The suffix net maximizes expected reward less cost. These objectives have different optimal policies.
* gaps.csv reports the free optimum minus the matching restricted optimum and separately minus the practical switch. Strict inequalities are tested before decimal conversion.
* witness.py and exploration.csv give a separate exploratory search after observing equal maximum qualification probabilities in the planned grid. The initial probe and structured grid overlap. All search entries are retained. An A pilot was evaluated at each point. The displayed witness uses equal routing weights and confirms the strict inequality by exact forward propagation. The exploratory search demonstrates existence and cannot estimate how often a pilot helps.
* results.tex contains the manuscript subsection.
