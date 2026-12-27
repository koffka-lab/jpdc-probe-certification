# Which release policy should a team fund?

The [public protocol](https://github.com/koffka-lab/jpdc-probe-certification/blob/27f013deea264f6113a69b4f3b2c902895a279a4/jss/supplement/decision/PLAN.md) preceded the WebP measurements and both queue panels. SQL, interpreter and synthetic evidence was already available. The plan specifies comparisons, not a frozen implementation. The extra profile weights, matched builds, upper power limit, multiplicity check and break-even intervals are exploratory.

## Running locally

Use the parent [replication guide](../README.md) for the complete run. From this directory the following commands reproduce this section alone. Use a copy because the generators write tables locally. Source observations remain unchanged. Use Python 3.12 without optimization, NumPy, SciPy, pandas, Matplotlib and g++ with C++17.

```sh
python3 -B audit_codec.py
python3 -B sensitivity.py --check
python3 -B queues.py
python3 -B audit.py --all
python3 -B robustness.py
python3 -B economics.py
python3 -B pairs.py
python3 -B power.py
```

See [WebP measurement instructions](README_codec.md) to repeat the codec runs. The queue studies need only the archived input arrays. The [SQL release directory](../releases/) supplies the SQL census, original paired records and C++ mixture bounds. No new network calls are made.

## Trial records and policy choices

The sql.npz and webp.npz files store an array of 256 by 16 configuration ids and a trace array indexed by budget (3072, 6144, 12288), queue, policy (direct, switch, pilot, interleave, price), position and field. The eight fields are available cap, bill, approval, actual calls A, B and C, calls contributing to the pool before it freezes and local-only calls before the pooled pass. The last field excludes all targeted calls after that pass. A zero bill represents an unstarted proposal. Positions are preserved, including when a small balance permits no testing.

A fresh NumPy generator with seed sequence [261226, case index, queue index] yields each input. Case index is 0 for SQL and 1 for WebP. The proposal order is drawn first. Independent indices for the three endpoint streams and a separate routing tape follow. Queues have 16 proposals and the cap is 768 billed calls each. SQL uses two independently shuffled sets of eight. WebP selects a build and quality triple uniformly over 192 combinations. Releases share a queue budget only, never test evidence. Eligibility is computed with integer inequalities from the complete empirical law and is hidden from the policy.

The C++ controller checks feasibility before each batch. Direct uses the entire remaining routed label tape. The other methods use the lower bound in the article based on the shortest possible pooled suffix. It is exact with mandatory initial routing and unrestricted subsequent redirection. It is conservative for pilot and interleaving. Only censoring can inspect future labels. On a fresh randomized stream, censoring truncates a policy whose sampling decisions otherwise depend only on the past. Do not select routing after revealing the next label. Targeted calls never update the pooled test.

Before passing the pool, the pilot performs three full batches, one on each endpoint. Interleave and price choose one full local batch for every two routed batches while both aggregate and local tests remain unresolved. Price uses the largest optimistic residual count divided by endpoint price, with a common sentinel 1537 for an unreachable count in the 1536-observation lookup range. It optimizes no known utility. All four flexible policies recompute their highest unresolved bound after every post-pool call. Ties favour the lowest index. All charge 16 per started batch, stop immediately on qualification and use the same error split. A separate work measure prices executed calls at 1, 2 and 4. It does not replace the queue bill.

## Tables and numerical checks

* The two summary files give per-queue means. The failed count includes only started unapproved investigations. The missed count includes all eligible proposals without an approval. The net columns deduct the entire bill from the assumed value of true approvals. The paired files give policy differences with pointwise 95% Student intervals across 256 queues. Gains and losses refer to proposal identity. Positive and negative counts in the paired files refer to changes in the queue total.
* audit.py uses an independent Python controller, exact integer crossing tests and separate numerical inversion for upper-bound rankings. The full command verifies 122,880 eight-field records. Without --all it checks accounting and reports for every queue and dispatch for three queues per workload. The C++ generator separately reproduces all 4,096 matched full-cap SQL runs from the single-candidate study.
* sensitivity.csv covers 162 combinations of cap, omitted layout and weighting. Within the eligible and ineligible classes, weights are uniform. Equal weighting of all remaining layouts generally changes the class share. Each pointwise interval is over the original paired blocks. Ratios are computed from unrounded means.
* robustness.npz stores ids, per-proposal bills and approvals under each individual build (shared quality triples and tapes across builds) and equal weights on 96 unique profiles. A fresh generator uses case index 2. The first two designs differ at nine eligibility thresholds, the final two builds agree on every score. The same unsafe 0.6.1 proposal was approved by every method at zero-based queue 201, position 0, configuration 61. boundary.csv stratifies the original panel by eligibility and the planned near criterion.
* pairwise.csv provides a post hoc sensitivity to multiple comparisons. At the primary allowance each family contains all ten policy pairs across both applications, separately for approvals and bills. The adjusted intervals use two-sided Student quantiles with 0.05 divided by 20. The build and profile checks have pointwise intervals only.
* incremental.csv uses the paired covariance of extra expenditure and extra true yield to invert a Student interval for the linear net difference (Fieller construction). The crossing is reported for an observed positive gain. Bounded intervals are reported only when the denominator has a positive lower endpoint. A missing crossing must not be treated as zero. economics.py also draws the vector figure.
* power.csv reports individual local passage probabilities by 768 and the probability that the sum of three independent crossing counts fits. The latter is an upper bound on any schedule using these local tests, regardless of the pooled test. The program uses exact integer comparisons for each Bernoulli threshold, verifies them using log beta functions and propagates unabsorbed integer weights over failure counts. Weights that can no longer reach any later crossing can be dropped. Per-call absorption probabilities are converted to doubles for convolution.

All results describe random requests from a specified finite population. A queue resampling interval contains no information about which releases will enter a real team's queue.
