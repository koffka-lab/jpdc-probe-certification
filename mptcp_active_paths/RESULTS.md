# Certification acquisition over four active MPTCP paths

**All frozen operational criteria pass in this controlled population.**

The fixed confirmation comprises 40 fresh contracts, 240 acquisition workflows and 40 immediate-reactive jobs. Every job attempts 128 subsequent records. The three acquisition controls use the same confidence protection, source access, target, variance allocation, risk requirement and nominal repayment gate. The difference is their stopping rule. All outcomes, including fallback and unsuccessful investigations, remain in the analysis.

The protocol, controller, transport and primary analysis were frozen publicly before confirmation: https://github.com/koffka-lab/jpdc-probe-certification/commit/06913001e0d79e47d25bfa786ba23d3d8a52af6c . The earlier paced study and all development pilots remain separate; none is counted among these forty contracts.

## Prespecified decision

| Criterion | Outcome |
|---|---|
| At least 10% lower constrained acquisition time against each control; adjusted paired CIs below zero | PASS |
| At least 5% lower constrained complete-job time against each control; adjusted paired CIs below zero | PASS |
| All three higher-budget success bounds exceed 0.90; no control-only replacement at either allowance | PASS |
| At least 15% lower constrained secondary-path acquisition traffic against each control; adjusted paired CIs below zero | PASS |
| Higher-budget returned policies reduce both deployment payload and interface bytes, with adjusted CIs below zero | PASS |
| Each path carries at least 5% of aggregate transmitted interface bytes in every method/allowance cell | PASS |

No condition or comparator is removed after observing results. Percentage requirements concern observed mean reductions; adjusted intervals test a nonzero paired difference, not a guaranteed minimum population percentage reduction. The six criteria jointly define the full claim. Passing an individual criterion supports only that narrower finding.

## Executed workflows and costs

Four virtual paths each offer 32 Mbit/s and 0.2 ms one-way delay. Records have 4, 32 or 256 chunks of 4096 bytes. A window of 32 outstanding chunks allows concurrent subflow use. Initial receipt history is measured at 16 ms, with reactive and cheap continuation deadlines of 256 and 64 ms. The target chooses the cheap continuation with probability 0.30. Each context has a marginal risk target of 0.15. Actual receiver acknowledgements determine failures; no synthetic erasure bit is supplied.

The optional nominal allowances are 96 and 6144 units per context. Each contract starts with 100 routine reactive observations per context. Jobs pay connection setup, warm-up, controller computation, unsuccessful audit observations, management requests, outstanding traffic, cancellation and cleanup. Nominal units are separate from measured elapsed time and bytes.

| Allowance/context | Method | Replacements | Acquisition (s) | Complete job (s) | Secondary audit traffic (MiB) | Timely records / 128 |
|---:|---|---:|---:|---:|---:|---:|
| 0 | Immediate reactive | 0/40 | 1.816 | 9.480 | 3.764 | 127.90 |
| 96 | Guarded threshold | 0/40 | 3.920 | 11.445 | 9.999 | 127.95 |
| 96 | Joint completion | 0/40 | 2.875 | 10.463 | 7.474 | 128.00 |
| 96 | Priced marginal | 0/40 | 3.892 | 11.583 | 9.835 | 127.95 |
| 6144 | Guarded threshold | 40/40 | 36.099 | 43.188 | 128.623 | 119.25 |
| 6144 | Joint completion | 40/40 | 36.218 | 43.332 | 130.774 | 119.35 |
| 6144 | Priced marginal | 40/40 | 36.075 | 43.171 | 130.285 | 119.22 |

Immediate reactive makes no replacement by design; its zero replacement count is not failed admission. Secondary traffic sums bidirectional interface counters on paths 2–4. It is a proxy for use of metered links, not a carrier bill or measured monetary saving.

### Paired comparisons at the constrained allowance

Differences are joint completion minus the control. Intervals are paired Student 95% intervals adjusted across four contrasts per endpoint, using the forty blocks as replicates.

| Control | Metric | Difference [adjusted CI] | Mean reduction |
|---|---|---:|---:|
| Guarded threshold | Acquisition time (s) | -1.045 [-1.223, -0.868] | 26.67% |
| Guarded threshold | Secondary audit traffic (MiB) | -2.525 [-3.077, -1.974] | 25.26% |
| Guarded threshold | Complete-job time (s) | -0.982 [-1.294, -0.670] | 8.58% |
| Guarded threshold | Complete-job traffic (MiB) | -3.674 [-4.317, -3.031] | 6.38% |
| Guarded threshold | Complete-job timely payload (MiB/s) | 0.334 [0.227, 0.441] | -9.55% |
| Priced marginal | Acquisition time (s) | -1.017 [-1.185, -0.849] | 26.14% |
| Priced marginal | Secondary audit traffic (MiB) | -2.361 [-2.823, -1.899] | 24.01% |
| Priced marginal | Complete-job time (s) | -1.120 [-1.461, -0.779] | 9.67% |
| Priced marginal | Complete-job traffic (MiB) | -3.451 [-3.994, -2.907] | 6.02% |
| Priced marginal | Complete-job timely payload (MiB/s) | 0.374 [0.267, 0.481] | -10.82% |

For useful goodput, a positive difference favors joint; the “reduction” column is retained as a signed arithmetic description, not a benefit label. All higher-allowance contrasts, controller time and renewal-inclusive comparisons are in `contrasts.csv`. An interval containing zero is inconclusive, not equivalence.

## Replacement and service outcomes

| Method | Higher-allowance replacements | Simultaneous one-sided success lower bound |
|---|---:|---:|
| Guarded threshold | 40/40 | 0.90271 |
| Joint completion | 40/40 | 0.90271 |
| Priced marginal | 40/40 | 0.90271 |

The bounds allocate 0.05/3 across the three higher-allowance cells. They assume independent block replication within the specified controlled design, not a representative field population.

| Allowance/context | Comparator | Comparator replaces, joint does not | Joint replaces, comparator does not |
|---:|---|---:|---:|
| 96 | Guarded threshold | 0 | 0 |
| 96 | Priced marginal | 0 | 0 |
| 6144 | Guarded threshold | 0 | 0 |
| 6144 | Priced marginal | 0 | 0 |

The larger-allowance returned-policy comparisons retain fallback on unsuccessful contracts. Reduced transmission can arise by discarding partially sent large records. It is therefore a resource/service tradeoff, not faster delivery of an identical completed workload.

| Method | Deployment payload reduction | Interface-byte reduction | Deadline failures | Reactive deadline failures |
|---|---:|---:|---:|---:|
| Guarded threshold | 12.03% | 12.02% | 0.0684 | 0.0008 |
| Priced marginal | 11.89% | 11.89% | 0.0686 | 0.0008 |
| Joint completion | 11.78% | 11.77% | 0.0676 | 0.0008 |

Full paired intervals are in `policy_comparison.csv`. The following size table makes the service cost visible; the marginal context constraint does not impose the same guarantee for every size subgroup.

| Allowance/context | Method | Record size (KiB) | Requests | Failure fraction |
|---:|---|---:|---:|---:|
| 0 | Immediate reactive | 16 | 765 | 0.0000 |
| 0 | Immediate reactive | 128 | 3159 | 0.0000 |
| 0 | Immediate reactive | 1024 | 1196 | 0.0033 |
| 96 | Guarded threshold | 16 | 765 | 0.0000 |
| 96 | Guarded threshold | 128 | 3159 | 0.0000 |
| 96 | Guarded threshold | 1024 | 1196 | 0.0017 |
| 96 | Joint completion | 16 | 765 | 0.0000 |
| 96 | Joint completion | 128 | 3159 | 0.0000 |
| 96 | Joint completion | 1024 | 1196 | 0.0000 |
| 96 | Priced marginal | 16 | 765 | 0.0000 |
| 96 | Priced marginal | 128 | 3159 | 0.0000 |
| 96 | Priced marginal | 1024 | 1196 | 0.0017 |
| 6144 | Guarded threshold | 16 | 765 | 0.0000 |
| 6144 | Guarded threshold | 128 | 3159 | 0.0006 |
| 6144 | Guarded threshold | 1024 | 1196 | 0.2910 |
| 6144 | Joint completion | 16 | 765 | 0.0000 |
| 6144 | Joint completion | 128 | 3159 | 0.0003 |
| 6144 | Joint completion | 1024 | 1196 | 0.2885 |
| 6144 | Priced marginal | 16 | 765 | 0.0000 |
| 6144 | Priced marginal | 128 | 3159 | 0.0000 |
| 6144 | Priced marginal | 1024 | 1196 | 0.2935 |

The frozen primary analysis accidentally retains the paced-study size labels. `service_analysis.py` reconstructs all actual sizes without changing any decision or prospective result. Use `deployment_sizes_corrected.csv` and `size_summary_corrected.csv`; `ANALYSIS_CORRECTION.md` documents the correction, and the original incomplete outputs remain archived. Corrected totals reconcile exactly to all context-level records and failures.

## Actual use of the four paths

| Allowance/context | Method | Path 1 TX share | Path 2 | Path 3 | Path 4 |
|---:|---|---:|---:|---:|---:|
| 0 | Immediate reactive | 29.40% | 26.23% | 23.77% | 20.60% |
| 96 | Guarded threshold | 29.98% | 26.22% | 23.52% | 20.28% |
| 96 | Joint completion | 29.55% | 26.22% | 23.72% | 20.51% |
| 96 | Priced marginal | 30.00% | 26.47% | 23.64% | 19.88% |
| 6144 | Guarded threshold | 29.06% | 26.40% | 23.89% | 20.64% |
| 6144 | Joint completion | 28.77% | 26.85% | 23.63% | 20.74% |
| 6144 | Priced marginal | 28.61% | 26.64% | 24.03% | 20.73% |

These are data-interface counters, including protocol overhead. Socket checks additionally verify four distinct address pairs and absence of TCP fallback. Active use does not prove scheduler optimality, independent WAN behavior or four-host physical scalability.

## Immediate operation, renewal and evidence lifetime

| Allowance/context | Method | Job difference versus immediate reactive, adjusted CI (s) |
|---:|---|---:|
| 96 | Guarded threshold | 1.965 [1.614, 2.316] |
| 6144 | Guarded threshold | 33.709 [30.670, 36.747] |
| 96 | Priced marginal | 2.103 [1.724, 2.482] |
| 6144 | Priced marginal | 33.691 [30.369, 37.013] |
| 96 | Joint completion | 0.983 [0.566, 1.400] |
| 6144 | Joint completion | 33.852 [30.469, 37.235] |

The executed jobs contain 128 records. The nominal repayment gate assumes 6000 remaining records and does not guarantee wall-time or byte repayment. Exploratory break-even ratios in `lifetime_diagnostics.csv` use means over all contracts and paired block bootstrap intervals, retain nonpositive-saving cases as infinite, and assume a compatible future law. They are not observed long-job savings or individual-contract guarantees.

Standing evidence and topology setup cost a mean 15.194 s per contract. Full renewal adds this measured expense to every method, including immediate reactive. Thus paired absolute differences are unchanged, but percentage savings shrink. Renewal is a second ledger for these same contracts, not another independent population. Guest boot is common testbed preparation outside per-job measurement.

## Scope, prior results and reconstruction

The complete earlier 48-block paced study is retained: acquisition time fell by 13.0–17.6% with matched replacements, but the eight-path complete-job contrast against priced marginal remained inconclusive. Almost all payload used its primary path. This active-path follow-up changes the workload, pipeline and historical prefix, so it is not a controlled attribution of the improvement to any one of those changes.

Development included an eight-path case with doubled payload that did not qualify its baseline. That failure is retained; because payload also changed, it does not establish that eight paths alone cause failure. Confirmation is limited to the four-path regime specified before these forty contracts.

Recorded-state reconstruction is **PASS** over 160,332 episodes, 5,464 calls, 2,594 confidence states and 47 structural stops, with 0 recorded transport errors. Reconstruction verifies raw ACK outcomes, workload indices, controller records, resource ledgers, subflow addresses and decision gates. It reuses frozen mathematical routines and is not an independent implementation of those bounds.

The transport uses genuine Linux MPTCP in a QEMU TCG guest with virtual links on one host. It does not measure independent physical WANs or native-hardware throughput. Persistent runtime state and unobserved drift can violate independence and transfer assumptions, so physical certificates remain nominal. Configuration fingerprints and expiry checks establish evidence bookkeeping, not an empirical reliability guarantee.

Reconstruct with `python mptcp_active_paths/analyze.py`, then `service_analysis.py`, `lifetime_analysis.py` and `make_report.py`. The raw archive and public frozen source identify all dependencies and preserve every pilot and confirmation block. The experiment adds empirical evidence, not a new MPTCP scheduler, RL method or general mathematical theorem.


## Renewal and stopping decomposition

| Control | Endpoint | Saving with routine evidence | Saving with full renewal |
|---|---|---:|---:|
| Guarded threshold | acquisition_wall | 26.67% | 5.47% |
| Guarded threshold | secondary_acquisition_bytes | 25.26% | 4.17% |
| Guarded threshold | complete_job_wall | 8.58% | 3.69% |
| Priced marginal | acquisition_wall | 26.14% | 5.33% |
| Priced marginal | secondary_acquisition_bytes | 24.01% | 3.91% |
| Priced marginal | complete_job_wall | 9.67% | 4.18% |

The exploratory renewal-frequency boundary and its assumptions are in `OPERATIONAL_DIAGNOSTICS.md` and `renewal_diagnostics.csv`; this experiment does not estimate a real field renewal rate. Run `operational_diagnostics.py` before generating this report.

| Allowance/context | Method | Terminal reason | Workflows | Mean charged acquisition (s) |
|---:|---|---|---:|---:|
| 0 | Immediate reactive | immediate | 40 | 1.816 |
| 96 | Guarded threshold | budget | 40 | 3.920 |
| 96 | Joint completion | structural_stop | 40 | 2.875 |
| 96 | Priced marginal | budget | 33 | 3.875 |
| 96 | Priced marginal | structural_stop | 7 | 3.969 |
| 6144 | Guarded threshold | certified | 40 | 36.099 |
| 6144 | Joint completion | certified | 40 | 36.218 |
| 6144 | Priced marginal | certified | 40 | 36.075 |

## Exploratory measured break-even ratios

| Method | Resource | Remaining-record crossing | Descriptive bootstrap interval |
|---|---|---:|---|
| Joint completion | wall | 8,077 | [5,715, 13,226] |
| Joint completion | interface_bytes | 4,510 | [4,045, 5,040] |
| Guarded threshold | wall | 7,741 | [5,625, 12,180] |
| Guarded threshold | interface_bytes | 4,362 | [3,885, 4,922] |
| Priced marginal | wall | 7,781 | [5,400, 13,360] |
| Priced marginal | interface_bytes | 4,437 | [3,989, 4,943] |

These are ratios of mean incremental nondeployment expenditure to mean per-record deployment saving, retaining every returned policy. They are separate from the nominal repayment gate and are not guarantees for individual contracts or an observed future evidence lifetime. The bootstrap keeps nonpositive-saving draws as unbounded.
