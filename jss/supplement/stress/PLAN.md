# Known-risk simulation protocol

Written before generating this study's outcomes. This local plan has no independent timestamp. The experiment probes robustness to process violations. No simulations enter the release benchmark.

Use 4,096 independent paired repetitions within each law. Cap new calls at 768 and bill each started set of 16. At the origin and every 16 calls apply the optimistic abandonment check for each policy. Stop for approval at the first qualifying call. Use three endpoints in order A, B and C, independent routed labels with probabilities (.6,.3,.1), aggregate limit .15, local limit .25, and retained Jeffreys mixture upper bounds with error .025 for the pool and .025/3 per endpoint. Both policies freeze the pool at first passage on the 16-call grid and update the chosen local bound after each call. Direct continues the label tape. Switch chooses the largest unresolved retained bound after pooled passage, breaking ties by earliest index. Charge abandonment as well as approvals.

Independent stationary endpoint probabilities in the study are

| ID | pA | pB | pC |
|---|---|---|---|
| Good | .025 | .04 | .08 |
| PoolLow | .14 | .15 | .20 |
| PoolHigh | .14 | .15 | .22 |
| LocalLow | .03 | .05 | .249 |
| LocalHigh | .03 | .05 | .251 |
| Bad | .18 | .21 | .32 |

Repeat the six profiles with independent stationary Markov streams. Each endpoint copies its preceding outcome with probability .90 and otherwise redraws independently from its Bernoulli law. Pair policies on endpoint invocation indices for both families. Also test a common incident by global call index, starting in stationarity with probability .12 of incident and copying the previous state with probability .95, otherwise redrawing. All endpoints fail during incidents. Outside incidents use independent (.03,.05,.17) outcomes. Include an independent control with the incident law's marginal rates. Pair the incident case on physical call index and the tape. Different policies may see different sequences on the same endpoint.

For version changes, carry 256 historical routed observations from (.01,.02,.03) to Bad and from Bad to Good, using the same checking rules without stopping on the historical prefix. Compare each with a reset at the boundary on the very same post-change tape and potential outcomes as the independent Bad or Good experiment. Costs start at the boundary. The target throughout each new test is the new law's risk, including at the initial inspection of retained evidence.

Primary endpoint is any retained upper bound below its true marginal risk at any check through stopping, including initialization. Check individual endpoint risks and the weighted pooled mean. Separate any-local misses, pool misses and their union. Also report approvals, unsafe approvals per repetition, paired approvals gained or lost by switching and by resetting, and actual and billed calls averaged over all repetitions. Use exact two-sided 95% binomial intervals for the within-law simulation probabilities, without simultaneous interval claims. Unsafe means any true constraint is violated. Pointwise marginals of dependent streams are the reference risks, not conditional forecasts after adaptive observations. The .05 simultaneous guarantee is evaluated only under fresh independent stationary laws. The shared-incident coupling also removes the common endpoint-sequence premise of the pathwise comparison.

