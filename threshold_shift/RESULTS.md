# Frozen threshold-shift confirmation

The study supplies evidence of premature abandonment by the original risk threshold and its 16-observation guard, but does not establish superiority over the 64-observation guard. All findings are from generated conditional-outcome laws with measured controller time, not a new physical deployment.

The protocol, executable controllers, analysis and dependency hashes were publicly frozen before outcomes in commit [0bff3d2afbcec149cb0220d808376d76b31ffc43](https://github.com/koffka-lab/jpdc-probe-certification/commit/0bff3d2afbcec149cb0220d808376d76b31ffc43). It contains 960 independent contracts, eight cells and 4800 separately executed workflows. No new controller was tuned. Structural screening has exactly the same 480 individual replacements as ordinary variance. All baseline admissions pass. Every all-success structural cell has a simultaneous success lower bound of 0.95859; per-cell lost-replacement probability upper bounds are 0.04141. These are unconditional probabilities within the declared laws.

## Main comparison

At quota 1536/context under the changed replacement mixture, all methods seek the same target policy:

| Method | Replacements / 120 | Mean additional acquisition | Mean total cost |
|---|---:|---:|---:|
| variance | 120 | 69,427.7 | 6,135,941.2 |
| structural | 120 | 69,436.6 | 6,135,950.1 |
| threshold | 0 | 0.5 | 7,540,055.3 |
| threshold_warm16 | 65 | 31,677.8 | 6,925,775.4 |
| threshold_warm64 | 117 | 67,072.0 | 6,182,710.1 |

Relative to the 16-observation guard, screening recovers 55 replacements (45.83 percentage points; paired exact p=5.55e-17). Extra acquisition averages 37758.8 normalized units, just 4.56% of recovered expected deployment savings. Mean total cost falls by 789825.3 units, with multiplicity-adjusted paired interval [-1132353.0,-447297.5], an 11.40% lifecycle reduction. All four prespecified practical-rescue criteria pass against the original threshold and the 16 guard in this cell.

The 64 guard succeeds on 117/120, with lower success bound 0.91380, which meets the declared 0.90 requirement. Screening's three recovered replacements are not statistically conclusive (paired p=0.25). Its adjusted cost interval [-145215.8,51695.9] includes zero. No prespecified rescue criterion passes against this stronger comparator as a whole. This result remains in the main report, not hidden in an archive.

## Why premature stopping occurs

The implemented empirical estimator is (k+0.5)/(n+1). An unobserved action therefore contributes a/2 to the estimated target risk. The original rule stops when (1-a)*estimated_baseline+a/2 exceeds 0.16. At a=0.2, baseline estimates above 0.075 trigger immediate stopping. At a=0.4 the threshold is exceeded even at baseline estimate zero. This elementary implementation diagnostic motivates the frozen design; it is not new statistical theory or a general indictment of threshold methods. The 16 guard removes immediate cold-start stopping but can still cross the cutoff under noisy maximum-over-context estimates. The 64 guard substantially remedies that failure in the tested laws.

In the higher-quota baseline-shift cell, screening and both guarded controls certify 120/120 while the unguarded rule certifies none. Screening lowers total cost by 9.12% against the unguarded rule, but both guarded rules cost slightly less than screening. No baseline-shift advantage over those guards is claimed.

## Every prespecified condition

| Law | Quota/context | Structural = variance | Original threshold | Guard 16 | Guard 64 |
|---|---:|---:|---:|---:|---:|
| control | 192 | 120/120 | 120/120 | 120/120 | 120/120 |
| control | 1536 | 120/120 | 120/120 | 120/120 | 120/120 |
| baseline_shift | 192 | 0/120 | 0/120 | 0/120 | 0/120 |
| baseline_shift | 1536 | 120/120 | 0/120 | 120/120 | 120/120 |
| mixture_shift | 192 | 0/120 | 0/120 | 0/120 | 0/120 |
| mixture_shift | 1536 | 120/120 | 0/120 | 65/120 | 117/120 |
| adverse_shift | 192 | 0/120 | 0/120 | 0/120 | 0/120 |
| adverse_shift | 1536 | 0/120 | 0/120 | 0/120 | 0/120 |

No shifted target replaces at the smaller quota. There, continuing investigation costs more than the original threshold's immediate fallback. In adverse-risk conditions all methods refuse replacement and the original threshold saves the most. The control law gives matched outcomes with slight structural overhead. Complete paired costs, success outcomes, context counts, tariffs and historical-count breakdowns remain in the CSV files.

## Independence and operational scope

The scenarios were chosen to test a known mechanism before generating any of these outcomes; they are not an independently sampled field population. Across contracts, baseline risk and policy mixture change. Each contract draws fresh historical evidence from its own current law, so no invalid reuse across a changing law occurs. The baseline-shift law permits a cheap source with lower failure risk, representing a different completion source rather than a shorter deadline for the same source. Its field prevalence is not established.

All historical evidence, failed attempts, and measured controller processing are charged. Total cost uses expected deployment costs under the generating law; replacement itself uses confidence and repayment gates, never true simulator risks. Higher-quota horizons are 491520 or 1966080 remaining rounds. Practical availability of those lifetimes, wall-time repayment and physical transfer are not established. The rescue criterion additionally requires at least a 20-point replacement gain, structural success lower bound above 0.90, an adjusted total-cost interval below zero and extra acquisition at most 25% of recovered expected deployment savings.

The earlier 720-contract study and its failed 20% portfolio criterion remain unchanged. Studies are not pooled. The new result strengthens a conditional comparison against specified threshold implementations; it does not establish the structural rule as universally preferable.

## Validation

Independent reconstruction passes all 13576 acquired-prefix checkpoints, numerical ledgers and final confidence gates, 173 structural stops and threshold-stop eligibility. No passing variance continuation is removed. The 358191262 acquired observations are simulator-generated, batched Bernoulli outcomes, not executed network packets or deployment rounds. `rescue_records.json` records every threshold stop followed by structural success, including the observed counts and final risk bounds.
