# GPU qualification: complete effect-size assessment

The frozen primary request supports lower fully charged qualification expenditure against all three controls, with identical observed replacement and returned-service outcomes. The interpretation uses measured effect size and paired uncertainty without a minimum percentage cutoff.

## Primary comparison

All costs include full baseline renewal, model loading and compilation/warmup, generation, functional testing, controller processing and the assigned fixture preparation share. They are measured stopped-prefix workload accounts; the alternatives were not independently timed standalone jobs.

| Control | Joint seconds | Control seconds | Saving | Joint minus control, adjusted interval (s) |
|---|---:|---:|---:|---|
| guarded | 409.476 | 438.426 | 6.60% | -28.950 [-48.265, -9.634] |
| priced_marginal | 409.476 | 438.491 | 6.62% | -29.015 [-48.331, -9.698] |
| budget_marginal | 409.476 | 416.405 | 1.66% | -6.929 [-12.965, -0.893] |

All methods replace on the same 2/16 primary blocks and pass 382/512 validation requests. Across the complete six-setting panel, there are no paired replacement or returned-service discordances. These paired outcomes do not constitute an independent population noninferiority guarantee.

## All six settings

| Risk limit | Optional calls | Control | Saving | Adjusted cost-difference interval (s) | Replacements, each method |
|---:|---:|---|---:|---|---:|
| 0.25 | 64 | guarded | 9.619951% | [-34.605525, -16.913281] | 0/16 |
| 0.25 | 64 | priced_marginal | 9.919579% | [-32.473527, -20.826614] | 0/16 |
| 0.25 | 64 | budget_marginal | 0.934988% | [-4.703911, 0.135646] | 0/16 |
| 0.25 | 256 | guarded | 1.287419% | [-69.485135, 61.549083] | 0/16 |
| 0.25 | 256 | priced_marginal | 26.108442% | [-129.471017, -85.531333] | 0/16 |
| 0.25 | 256 | budget_marginal | 8.378980% | [-33.765071, -21.883382] | 0/16 |
| 0.35 | 64 | guarded | 7.742766% | [-29.555591, -14.145144] | 0/16 |
| 0.35 | 64 | priced_marginal | 7.746798% | [-29.567852, -14.157547] | 0/16 |
| 0.35 | 64 | budget_marginal | 0.833322% | [-4.572045, 0.196422] | 0/16 |
| 0.35 | 256 | guarded | 6.603128% | [-48.265439, -9.634163] | 2/16 |
| 0.35 | 256 | priced_marginal | 6.616966% | [-48.331389, -9.698156] | 2/16 |
| 0.35 | 256 | budget_marginal | 1.664025% | [-12.964959, -0.893202] | 2/16 |
| 0.45 | 64 | guarded | 0.295961% | [-2.804870, 1.200893] | 12/16 |
| 0.45 | 64 | priced_marginal | 0.299746% | [-2.816182, 1.191634] | 12/16 |
| 0.45 | 64 | budget_marginal | -0.000001% | [0.000001, 0.000003] | 12/16 |
| 0.45 | 256 | guarded | -0.007118% | [0.010860, 0.028509] | 16/16 |
| 0.45 | 256 | priced_marginal | -0.000001% | [0.000001, 0.000002] | 16/16 |
| 0.45 | 256 | budget_marginal | -0.000001% | [0.000002, 0.000004] | 16/16 |

## Accounting and verification

Charging the full reference fixture to every request leaves primary savings of 5.47%, 5.49% and 1.37%. Removing every comparator controller charge and assigning an extra whole-decision charge to joint leaves 6.58%, 6.58% and 1.62%; every corresponding adjusted interval supports a saving. The strongest-control interval is [-12.787, -0.711] seconds.

Independent reconstruction checks 1,482 decisions using a separate root solver and exhaustive integer completion, plus 1,536 renewal/acquisition batches and 256 service-validation batches. The study contains 7,168 fresh generations on 446 reserved prompts and no development prompts. All 18 published paired contrasts were independently recomputed for this revision.

## Reporting provenance

The original pre-execution protocol included a proposed 5% and 10-second promotion target against every control. The numerical analysis and original criterion result are retained unchanged. After outcomes, the author directed reporting of any measured improvement as a gain, with uncertainty and service outcomes separately stated. This changes manuscript inclusion and interpretation; it is not represented as a prospectively frozen zero-threshold success test. The primary setting, strongest comparator, full six-cell panel and statistical adjustments are unchanged.

The exact-JSON analysis repair and pre-execution fixture-transport repair are documented in ANALYSIS_REPAIR.json and FREEZE.json. The original parser output and preparation attempt remain retained. No outcomes were rerun or replaced.
