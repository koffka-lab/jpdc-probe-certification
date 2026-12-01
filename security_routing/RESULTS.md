# Security-aware routing: complete simulation results

This is a numerical defensive-routing model, not a live attack, production defense or new routing protocol. All methods share route selection and fallback; only the acquisition stopping rule changes. The primary decision assumes an independently commissioned qualification request. It does not establish that initiating qualification is preferable to immediate robust service.

Protocol, implementation and paired analysis were publicly frozen before 48 fresh contracts at [commit ac29c7197587](https://github.com/koffka-lab/jpdc-probe-certification/commit/ac29c7197587602e73d450117213c1e8795b21b5). Three implementation pilots remain excluded and archived. There are 480 qualification snapshots and 240 persistent-attack missions on the first 24 contracts; workflow counts are not independent-environment counts.

## Threats and service model

Three continuation bundles have one, two and three disjoint lanes, each with three relay nodes. Low fault tolerance has one lane, so a single overloaded relay can block continuation. Higher redundancy succeeds when a lane remains available, but a bundle-wide outage defeats all lanes. Initial attempts can succeed before continuation; an unreachable continuation therefore does not mean every application request fails. Tariffs 4, 8 and 16 charge redundancy/resource use as an illustrative normalized ledger.

Independent audit episodes reset queue state. Persistent missions retain DoS states and finite queues, use four stages (benign; low outage/medium congestion; medium outage/low congestion; recovery), and charge eight evidence renewals. Telemetry of stage configuration is assumed available at boundaries. Probe jobs occupy separate reset test windows and do not advance deployment slots; this is resource accounting, not end-to-end latency. Reset-episode certificates do not establish safety against persistent or adaptive attacks.

## All qualification outcomes

Additional cost includes unsuccessful audit resource expenditure and measured host acquisition CPU at one normalized unit per second. Renewal-inclusive cost adds the high-route baseline prefix. These are two accounts of the same observations.

| Law | Allowance/context | Method | Replacements | Additional cost | Including renewal |
|---|---:|---|---:|---:|---:|
| benign | 192 | guard256 | 16/16 | 229.583 | 4567.083 |
| benign | 192 | immediate | 0/16 | 0.010 | 4337.510 |
| benign | 192 | joint | 16/16 | 229.589 | 4567.089 |
| benign | 192 | priced_marginal | 16/16 | 229.584 | 4567.084 |
| benign | 192 | skip_small | 0/16 | 0.011 | 4337.511 |
| benign | 6144 | guard256 | 16/16 | 427.893 | 4765.393 |
| benign | 6144 | immediate | 0/16 | 0.011 | 4337.511 |
| benign | 6144 | joint | 16/16 | 427.894 | 4765.394 |
| benign | 6144 | priced_marginal | 16/16 | 427.894 | 4765.394 |
| benign | 6144 | skip_small | 16/16 | 427.895 | 4765.395 |
| congested | 192 | guard256 | 0/16 | 356.656 | 4656.656 |
| congested | 192 | immediate | 0/16 | 0.011 | 4300.011 |
| congested | 192 | joint | 0/16 | 243.905 | 4543.905 |
| congested | 192 | priced_marginal | 0/16 | 320.591 | 4620.591 |
| congested | 192 | skip_small | 0/16 | 0.011 | 4300.011 |
| congested | 6144 | guard256 | 0/16 | 8774.493 | 13074.493 |
| congested | 6144 | immediate | 0/16 | 0.012 | 4300.012 |
| congested | 6144 | joint | 0/16 | 7748.083 | 12048.083 |
| congested | 6144 | priced_marginal | 0/16 | 8762.001 | 13062.001 |
| congested | 6144 | skip_small | 0/16 | 7748.082 | 12048.082 |
| unreachable | 192 | guard256 | 0/16 | 357.343 | 4720.155 |
| unreachable | 192 | immediate | 0/16 | 0.010 | 4362.823 |
| unreachable | 192 | joint | 0/16 | 175.337 | 4538.150 |
| unreachable | 192 | priced_marginal | 0/16 | 225.961 | 4588.773 |
| unreachable | 192 | skip_small | 0/16 | 0.011 | 4362.824 |
| unreachable | 6144 | guard256 | 0/16 | 2089.085 | 6451.897 |
| unreachable | 6144 | immediate | 0/16 | 0.011 | 4362.824 |
| unreachable | 6144 | joint | 0/16 | 1327.025 | 5689.838 |
| unreachable | 6144 | priced_marginal | 0/16 | 1327.022 | 5689.834 |
| unreachable | 6144 | skip_small | 0/16 | 1327.026 | 5689.839 |

## Paired qualification contrasts

Joint minus control; 95% Student intervals adjusted across twelve comparisons per endpoint, with independent contract as unit. All effects remain, including ties and computational overhead.

| Law | Allowance | Control | Endpoint | Difference [interval] | Reduction | Lost / gained replacements |
|---|---:|---|---|---:|---:|---:|
| benign | 192 | guard256 | additional_cost | 0.006 [0.000, 0.012] | -0.003% | 0 / 0 |
| benign | 192 | guard256 | total_acquisition | 0.006 [0.000, 0.012] | -0.000% | 0 / 0 |
| benign | 192 | priced_marginal | additional_cost | 0.004 [-0.001, 0.010] | -0.002% | 0 / 0 |
| benign | 192 | priced_marginal | total_acquisition | 0.004 [-0.001, 0.010] | -0.000% | 0 / 0 |
| benign | 6144 | guard256 | additional_cost | 0.001 [-0.000, 0.002] | -0.000% | 0 / 0 |
| benign | 6144 | guard256 | total_acquisition | 0.001 [-0.000, 0.002] | -0.000% | 0 / 0 |
| benign | 6144 | priced_marginal | additional_cost | 0.000 [-0.001, 0.002] | -0.000% | 0 / 0 |
| benign | 6144 | priced_marginal | total_acquisition | 0.000 [-0.001, 0.002] | -0.000% | 0 / 0 |
| congested | 192 | guard256 | additional_cost | -112.752 [-141.001, -84.503] | 31.614% | 0 / 0 |
| congested | 192 | guard256 | total_acquisition | -112.752 [-141.001, -84.503] | 2.421% | 0 / 0 |
| congested | 192 | priced_marginal | additional_cost | -76.687 [-93.082, -60.291] | 23.920% | 0 / 0 |
| congested | 192 | priced_marginal | total_acquisition | -76.687 [-93.082, -60.291] | 1.660% | 0 / 0 |
| congested | 6144 | guard256 | additional_cost | -1026.410 [-1303.521, -749.299] | 11.698% | 0 / 0 |
| congested | 6144 | guard256 | total_acquisition | -1026.410 [-1303.521, -749.299] | 7.850% | 0 / 0 |
| congested | 6144 | priced_marginal | additional_cost | -1013.918 [-1283.922, -743.913] | 11.572% | 0 / 0 |
| congested | 6144 | priced_marginal | total_acquisition | -1013.918 [-1283.922, -743.913] | 7.762% | 0 / 0 |
| unreachable | 192 | guard256 | additional_cost | -182.006 [-205.067, -158.945] | 50.933% | 0 / 0 |
| unreachable | 192 | guard256 | total_acquisition | -182.006 [-205.067, -158.945] | 3.856% | 0 / 0 |
| unreachable | 192 | priced_marginal | additional_cost | -50.623 [-80.935, -20.312] | 22.404% | 0 / 0 |
| unreachable | 192 | priced_marginal | total_acquisition | -50.623 [-80.935, -20.312] | 1.103% | 0 / 0 |
| unreachable | 6144 | guard256 | additional_cost | -762.059 [-1383.639, -140.480] | 36.478% | 0 / 0 |
| unreachable | 6144 | guard256 | total_acquisition | -762.059 [-1383.639, -140.480] | 11.811% | 0 / 0 |
| unreachable | 6144 | priced_marginal | additional_cost | 0.004 [0.002, 0.005] | -0.000% | 0 / 0 |
| unreachable | 6144 | priced_marginal | total_acquisition | 0.004 [0.002, 0.005] | -0.000% | 0 / 0 |

## Persistent-attack missions

All requests, failed service, evidence renewal and unsuccessful investigation remain charged. Counts of replacement epochs are endogenous outcomes, not separate paired success populations. The complete CSVs retain failure runs, queue occupancy and unserved requests.

| Allowance | Method | Delivered / 8000 | Failed | Optional cost | Renewal cost | Total cost | Low / medium / high routes | Deadline / overflow / unreachable failures |
|---:|---|---:|---:|---:|---:|---:|---|---|
| 192 | guard256 | 7936.00 | 64.00 | 2255.75 | 34488.75 | 112980.70 | 1198.0 / 0.0 / 6802.0 | 22.4 / 29.0 / 12.6 |
| 192 | immediate | 7991.83 | 8.17 | 0.00 | 34488.75 | 120088.83 | 0.0 / 0.0 / 8000.0 | 0.2 / 0.0 / 8.0 |
| 192 | joint | 7936.00 | 64.00 | 1786.08 | 34488.75 | 112511.06 | 1198.0 / 0.0 / 6802.0 | 22.4 / 29.0 / 12.6 |
| 192 | priced_marginal | 7936.00 | 64.00 | 2108.25 | 34488.75 | 112833.20 | 1198.0 / 0.0 / 6802.0 | 22.4 / 29.0 / 12.6 |
| 192 | skip_small | 7991.83 | 8.17 | 0.00 | 34488.75 | 120088.83 | 0.0 / 0.0 / 8000.0 | 0.2 / 0.0 / 8.0 |
| 6144 | guard256 | 7936.00 | 64.00 | 11067.54 | 34488.75 | 121792.45 | 1198.0 / 0.0 / 6802.0 | 22.4 / 29.0 / 12.6 |
| 6144 | immediate | 7991.83 | 8.17 | 0.00 | 34488.75 | 120088.83 | 0.0 / 0.0 / 8000.0 | 0.2 / 0.0 / 8.0 |
| 6144 | joint | 7936.00 | 64.00 | 9192.62 | 34488.75 | 119917.58 | 1198.0 / 0.0 / 6802.0 | 22.4 / 29.0 / 12.6 |
| 6144 | priced_marginal | 7936.00 | 64.00 | 10798.33 | 34488.75 | 121523.26 | 1198.0 / 0.0 / 6802.0 | 22.4 / 29.0 / 12.6 |
| 6144 | skip_small | 7936.00 | 64.00 | 9192.62 | 34488.75 | 119917.58 | 1198.0 / 0.0 / 6802.0 | 22.4 / 29.0 / 12.6 |

## Mission contrasts

Descriptive paired Student intervals adjusted across eight comparisons per endpoint. These do not establish reset-audit transfer to persistent mission states.

| Allowance | Control | Endpoint | Joint-minus-control difference [interval] |
|---:|---|---|---:|
| 192 | guard256 | delivered | 0.000 [0.000, 0.000] |
| 192 | guard256 | failed | 0.000 [0.000, 0.000] |
| 192 | guard256 | optional_cost | -469.667 [-518.656, -420.678] |
| 192 | guard256 | baseline_cost | 0.000 [0.000, 0.000] |
| 192 | guard256 | total_cost | -469.645 [-518.648, -420.643] |
| 192 | guard256 | max_failure_run | 0.000 [0.000, 0.000] |
| 192 | guard256 | forwarding_copies | 0.000 [0.000, 0.000] |
| 192 | priced_marginal | delivered | 0.000 [0.000, 0.000] |
| 192 | priced_marginal | failed | 0.000 [0.000, 0.000] |
| 192 | priced_marginal | optional_cost | -322.167 [-352.220, -292.114] |
| 192 | priced_marginal | baseline_cost | 0.000 [0.000, 0.000] |
| 192 | priced_marginal | total_cost | -322.140 [-352.202, -292.079] |
| 192 | priced_marginal | max_failure_run | 0.000 [0.000, 0.000] |
| 192 | priced_marginal | forwarding_copies | 0.000 [0.000, 0.000] |
| 192 | skip_small | delivered | -55.833 [-64.148, -47.519] |
| 192 | skip_small | failed | 55.833 [47.519, 64.148] |
| 192 | skip_small | optional_cost | 1786.083 [1721.467, 1850.699] |
| 192 | skip_small | baseline_cost | 0.000 [0.000, 0.000] |
| 192 | skip_small | total_cost | -7577.777 [-7917.990, -7237.564] |
| 192 | skip_small | max_failure_run | 1.833 [1.300, 2.367] |
| 192 | skip_small | forwarding_copies | -4682.000 [-4848.530, -4515.470] |
| 192 | immediate | delivered | -55.833 [-64.148, -47.519] |
| 192 | immediate | failed | 55.833 [47.519, 64.148] |
| 192 | immediate | optional_cost | 1786.083 [1721.467, 1850.699] |
| 192 | immediate | baseline_cost | 0.000 [0.000, 0.000] |
| 192 | immediate | total_cost | -7577.777 [-7917.991, -7237.564] |
| 192 | immediate | max_failure_run | 1.833 [1.300, 2.367] |
| 192 | immediate | forwarding_copies | -4682.000 [-4848.530, -4515.470] |
| 6144 | guard256 | delivered | 0.000 [0.000, 0.000] |
| 6144 | guard256 | failed | 0.000 [0.000, 0.000] |
| 6144 | guard256 | optional_cost | -1874.917 [-2096.193, -1653.640] |
| 6144 | guard256 | baseline_cost | 0.000 [0.000, 0.000] |
| 6144 | guard256 | total_cost | -1874.878 [-2096.155, -1653.601] |
| 6144 | guard256 | max_failure_run | 0.000 [0.000, 0.000] |
| 6144 | guard256 | forwarding_copies | 0.000 [0.000, 0.000] |
| 6144 | priced_marginal | delivered | 0.000 [0.000, 0.000] |
| 6144 | priced_marginal | failed | 0.000 [0.000, 0.000] |
| 6144 | priced_marginal | optional_cost | -1605.708 [-1855.857, -1355.560] |
| 6144 | priced_marginal | baseline_cost | 0.000 [0.000, 0.000] |
| 6144 | priced_marginal | total_cost | -1605.681 [-1855.831, -1355.531] |
| 6144 | priced_marginal | max_failure_run | 0.000 [0.000, 0.000] |
| 6144 | priced_marginal | forwarding_copies | 0.000 [0.000, 0.000] |
| 6144 | skip_small | delivered | 0.000 [0.000, 0.000] |
| 6144 | skip_small | failed | 0.000 [0.000, 0.000] |
| 6144 | skip_small | optional_cost | 0.000 [0.000, 0.000] |
| 6144 | skip_small | baseline_cost | 0.000 [0.000, 0.000] |
| 6144 | skip_small | total_cost | -0.001 [-0.006, 0.003] |
| 6144 | skip_small | max_failure_run | 0.000 [0.000, 0.000] |
| 6144 | skip_small | forwarding_copies | 0.000 [0.000, 0.000] |
| 6144 | immediate | delivered | -55.833 [-64.148, -47.519] |
| 6144 | immediate | failed | 55.833 [47.519, 64.148] |
| 6144 | immediate | optional_cost | 9192.625 [9000.620, 9384.630] |
| 6144 | immediate | baseline_cost | 0.000 [0.000, 0.000] |
| 6144 | immediate | total_cost | -171.258 [-530.073, 187.556] |
| 6144 | immediate | max_failure_run | 1.833 [1.300, 2.367] |
| 6144 | immediate | forwarding_copies | -4682.000 [-4848.530, -4515.470] |

## Reconstruction and limitations

Reconstruction checked 2400 acquisitions and regenerated 1,448,159 observations. Maximum cost-ledger error: 0.0. Observed replacements violating the known reset-law risk: 0. These checks validate counts and accounting, not a new independent implementation of the confidence mathematics.

Queue capacity and processing rates, attack persistence, redundancy, renewal timing and tariff ratios are stipulated simulation parameters. There is no calibrated hardware cost, measured Internet attack, IDS evaluation, adaptive-attacker guarantee, or empirical evidence for field prevalence. The robust fallback is not subjected to sustained common-mode denial. Keeping a qualification opportunity is not itself evidence that acquiring it improves useful service. The full protocol and every unfavorable result remain public.
