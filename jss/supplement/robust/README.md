# Several prespecified traffic splits

This exploratory CPU simulation asks whether a list of required mixtures is enough to justify action-specific uncertainty bounds. Direct testing of a single mixture performed strongly in the main comparison and motivated this analysis. The alternative here shares one series of randomized tests across the entire list. The simulation addresses a different operating contract and is reported separately from the main portfolio study. No data from the earlier portfolios enter these trials.

## Reproduce

Run from this folder on Python 3.12 with NumPy and SciPy. The first command regenerates the three result files and replaces the local copies. The second reads existing outputs and checks them without rerunning the entire experiment.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 multi.py
python3 verify.py
```

The complete design is in `DESIGN.md`. The initial 240-call budget could not be divided evenly among eight streams in four-call batches. A divisibility assertion interrupted execution before production of any result tables. The final grid uses 480, 960 and 3,840. The design records that change. A local hash identifies this note without constituting a public preregistration.

## Releases and test schedules

The single context has a fixed vector of K independent Bernoulli failure probabilities during each block. Draw the vector once from the four profiles in the design. Sample 400 independent blocks for each K. Reuse each block across budgets, tests, release modes and mixture families. A fixed split is safe when its risk is at most 0.20. Every call costs one unit. Counts include the completed batch at which qualification occurs. No cost is assigned to computing the bounds.

For M=1 the only split is uniform. For M equal to K, 2K or 4K, form the convex combination of uniform and each unit vector, with respective weights 1−r and r for each of M/K equally spaced positive radii ending at 0.70. Every candidate is fixed before observing outcomes. At each K the same pseudo-random numbers drive the methods, to reduce comparison noise without requiring them to receive identical actions. Each simulation uses two independent arrays of independent uniform draws. One chooses actions and one generates the conditional outcomes.

- `separate_cs` divides calls evenly across the M targets. The action is sampled independently according to the target weights on every call. Each stream retains the running minimum of its Jeffreys-mixture upper endpoints. Columns of the reshaped random arrays are disjoint, so streams are independent conditional on the risk vector.
- `separate_bet` uses the same allocation and data as `separate_cs`, with the one-sided test below. For both separate methods freed calls are left unused, with no transfer among streams.
- `logged_bet` logs an independent uniform action on each call. For every target w, each binary failure Y produces the weighted outcome X=K w[A] Y, which lies between 0 and D=K max(w). Its conditional expectation given all past calls equals the target risk. The randomized action is revealed at its trial. The statistical guarantee averages over this randomization. It does not condition on a fixed realized future action list.
- `action_cs` takes four successive calls of one action and cycles in index order. For each action it retains the smallest upper confidence endpoint computed so far, including an initial upper bound of one. A target passes when the weighted sum of these endpoints is at most 0.20.

The Jeffreys upper bound solves the upper root of the likelihood-ratio equation B(f+1/2,n−f+1/2) / [π p^f(1−p)^(n−f)] = 1/δ with n trials and f failures. It is one if all trials have failed, including when n=0. Under the true parameter the nonnegative mixture likelihood ratio gives time-uniform coverage by the maximal inequality. The code verifies that these tabulated bounds are nondecreasing in failures and nonincreasing in sample size at fixed failures.

For a direct bet, use X=Y and D=1 on an independent stream, or the weighted X and D above on the logged stream. For each fixed fraction v in {0.05,0.20,0.40,0.60,0.80,0.95,0.995}, multiply one factor 1+v(0.20−X)/(D−0.20) per observation. Average these seven products with equal weights and accept upon crossing 1/δ at a checkpoint. If the true risk is at least 0.20, each multiplier is nonnegative and has conditional expectation at most one. Their products and the fixed average are nonnegative supermartingales starting at one. Thus the probability of a false crossing is at most δ. This argument requires no independence among the different targets on the same log. Computation aggregates log factors by counts of failures on the focused and remaining actions. Capping an individual exponential at exp(46) leaves every crossing unchanged because that value alone exceeds seven times the greatest threshold.

For individual releases, each direct test uses δ=0.05/M. The union bound protects the event of even one unsafe approval. For a single all-or-nothing release the individual direct tests can use δ=0.05. If any target is unsafe the family passes only if that particular test passes. There are no partial releases from this family decision. In both modes each action endpoint uses δ=0.05/K. Simultaneous coverage of the action vector protects all its fixed weighted averages.

## Stopping and records

Every rule also considers the best attainable evidence for the remaining schedule. For a Jeffreys endpoint keep the smaller of its current minimum and its value at the final available count with the present failure count. For betting multiply each current product by the remaining zero-failure factors. No future failures can improve upon this continuation. The same failure-free continuation attains all these optimistic values at once, including for the shared log. Therefore a target that has already qualified stays qualified, and a pending target with an insufficient optimistic bound can never qualify on the remaining schedule.

For individual decisions a shared stream ends after every target is either accepted or ruled out. Each independent stream stops at its own resolution. For the all-or-nothing decision any impossible target ends the campaign. Independent streams in that case run in synchronized rounds with one batch per unresolved stream. The simulator precomputes the paths to compare against unscreened operation. It checks prefix by prefix that a target declared impossible cannot qualify later, that each screened release matches its unscreened counterpart, and that screening never increases calls. The unscreened comparison still stops after approval. It does not use a futility test.

- `blocks.npz` stores integer records, loadable with NumPy without pickle. The keys are K, M, budget, all-or-nothing indicator and method index. The method order is in `methods`. Each row of `risk_class` gives the 400 profile indices for one K, ordered 2, 3, 5. Profiles 0 through 3 are constant 0.04, constant 0.15, evenly spaced 0.02 to 0.32 and constant 0.25. The array `rows` has dimensions 288 by 400 by 7. The fields are approvals, all-approved indicator, calls, unscreened calls, any-unsafe-approval indicator, number of unsafe approvals and number of safe targets.
- `summary.csv` contains every method and setting. Approval fraction is the mean number approved divided by M. In the all-or-nothing decision it equals the campaign pass frequency. `false_any_blocks` counts independent blocks with at least one unsafe release within that row. Reported counts do not establish calibration uniformly over all laws.
- `differences.csv` uses action bounds minus the named control. Fraction and all-pass differences are on the 0–1 scale. Intervals are unadjusted, descriptive, two-sided paired 95% Student intervals over the 400 independent blocks in the row. More and less yield count blocks with strictly greater or smaller numbers of approvals. Do not treat rows or the M target decisions as independent replications.
- `verify.py` checks all tables, reconstructs the first block of each risk profile at every K with M=4K and 960 calls, and checks all 96 resulting method and mode records. This second calculation uses Brent roots and individual logged multipliers, independently of the primary count implementation.

## Interpretation

Over the 27 multi-target settings with individual approvals, the shared betting rule had higher observed approval fractions than the action rule in all 27 and spent more in 18. For M>K, the action rule approved more targets than either separate method in every one of 18 settings while spending more. In the separate all-or-nothing comparison the shared betting method had higher observed approval frequency than action bounds in all 27 multi-target settings and spent more in 15. In no setting did more than one of the 400 blocks exhibit an unsafe approval for any one method and release mode. The grid is descriptive and the comparisons overlap. The evidence does not establish a ranking for other policies, endogenous actions, unequal prices, different logging probabilities or arbitrary deployments selected after inspecting data.
