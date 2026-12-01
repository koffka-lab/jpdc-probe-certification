"""Report the fixed four-active-path population without dropping failures."""
from pathlib import Path
import json,shutil
import pandas as pd
P=Path(__file__).resolve().parent
A=json.loads((P/'analysis.json').read_text());assert A['blocks']==40 and A['workflows']==280
D=pd.read_csv(P/'outcomes.csv');S=pd.read_csv(P/'summary.csv');C=pd.read_csv(P/'contrasts.csv')
Z=pd.read_csv(P/'size_summary_corrected.csv');PX=pd.read_csv(P/'path_bytes.csv')
names={'joint':'Joint completion','guard256':'Guarded threshold','priced_marginal_pure':'Priced marginal','immediate':'Immediate reactive'}
labels={'constrained_acquisition':'At least 10% lower constrained acquisition time against each control; adjusted paired CIs below zero',
 'constrained_complete_job':'At least 5% lower constrained complete-job time against each control; adjusted paired CIs below zero',
 'matched_replacement_requirement':'All three higher-budget success bounds exceed 0.90; no control-only replacement at either allowance',
 'secondary_acquisition_traffic':'At least 15% lower constrained secondary-path acquisition traffic against each control; adjusted paired CIs below zero',
 'target_transmission':'Higher-budget returned policies reduce both deployment payload and interface bytes, with adjusted CIs below zero',
 'active_paths':'Each path carries at least 5% of aggregate transmitted interface bytes in every method/allowance cell'}
lines=['# Certification acquisition over four active MPTCP paths','',
 '**All frozen operational criteria pass in this controlled population.**' if A['all_criteria_pass'] else '**The full frozen operational claim is not established: at least one prespecified criterion fails.**','',
 'The fixed confirmation comprises 40 fresh contracts, 240 acquisition workflows and 40 immediate-reactive jobs. Every job attempts 128 subsequent records. The three acquisition controls use the same confidence protection, source access, target, variance allocation, risk requirement and nominal repayment gate. The difference is their stopping rule. All outcomes, including fallback and unsuccessful investigations, remain in the analysis.','',
 'The protocol, controller, transport and primary analysis were frozen publicly before confirmation: https://github.com/koffka-lab/jpdc-probe-certification/commit/06913001e0d79e47d25bfa786ba23d3d8a52af6c . The earlier paced study and all development pilots remain separate; none is counted among these forty contracts.','',
 '## Prespecified decision','',
 '| Criterion | Outcome |','|---|---|']
for k,v in A['criteria'].items():lines.append(f"| {labels[k]} | {'PASS' if v else 'FAIL'} |")
lines+=['','No condition or comparator is removed after observing results. Percentage requirements concern observed mean reductions; adjusted intervals test a nonzero paired difference, not a guaranteed minimum population percentage reduction. The six criteria jointly define the full claim. Passing an individual criterion supports only that narrower finding.','',
 '## Executed workflows and costs','',
 'Four virtual paths each offer 32 Mbit/s and 0.2 ms one-way delay. Records have 4, 32 or 256 chunks of 4096 bytes. A window of 32 outstanding chunks allows concurrent subflow use. Initial receipt history is measured at 16 ms, with reactive and cheap continuation deadlines of 256 and 64 ms. The target chooses the cheap continuation with probability 0.30. Each context has a marginal risk target of 0.15. Actual receiver acknowledgements determine failures; no synthetic erasure bit is supplied.','',
 'The optional nominal allowances are 96 and 6144 units per context. Each contract starts with 100 routine reactive observations per context. Jobs pay connection setup, warm-up, controller computation, unsuccessful audit observations, management requests, outstanding traffic, cancellation and cleanup. Nominal units are separate from measured elapsed time and bytes.','',
 '| Allowance/context | Method | Replacements | Acquisition (s) | Complete job (s) | Secondary audit traffic (MiB) | Timely records / 128 |',
 '|---:|---|---:|---:|---:|---:|---:|']
for r in S.itertuples():
 lines.append(f'| {r.quota} | {names[r.method]} | {round(r.replacement*40)}/40 | {r.acquisition_wall:.3f} | {r.complete_job_wall:.3f} | {r.secondary_acquisition_bytes/2**20:.3f} | {r.delivered_records:.2f} |')
lines+=['','Immediate reactive makes no replacement by design; its zero replacement count is not failed admission. Secondary traffic sums bidirectional interface counters on paths 2–4. It is a proxy for use of metered links, not a carrier bill or measured monetary saving.','',
 '### Paired comparisons at the constrained allowance','',
 'Differences are joint completion minus the control. Intervals are paired Student 95% intervals adjusted across four contrasts per endpoint, using the forty blocks as replicates.','',
 '| Control | Metric | Difference [adjusted CI] | Mean reduction |','|---|---|---:|---:|']
for control in ['guard256','priced_marginal_pure']:
 for metric,label,scale in [('acquisition_wall','Acquisition time (s)',1),('secondary_acquisition_bytes','Secondary audit traffic (MiB)',2**20),('complete_job_wall','Complete-job time (s)',1),('job_bytes','Complete-job traffic (MiB)',2**20),('timely_payload_goodput','Complete-job timely payload (MiB/s)',2**20)]:
  r=C[(C.quota==96)&(C.control==control)&(C.metric==metric)].iloc[0]
  lines.append(f'| {names[control]} | {label} | {r.mean_difference/scale:.3f} [{r.lo/scale:.3f}, {r.hi/scale:.3f}] | {r.saving_pct:.2f}% |')
lines+=['','For useful goodput, a positive difference favors joint; the “reduction” column is retained as a signed arithmetic description, not a benefit label. All higher-allowance contrasts, controller time and renewal-inclusive comparisons are in `contrasts.csv`. An interval containing zero is inconclusive, not equivalence.','',
 '## Replacement and service outcomes','',
 '| Method | Higher-allowance replacements | Simultaneous one-sided success lower bound |','|---|---:|---:|']
for r in A['success']:lines.append(f"| {names[r['method']]} | {r['successes']}/{r['n']} | {r['simultaneous_lower']:.5f} |")
lines+=['','The bounds allocate 0.05/3 across the three higher-allowance cells. They assume independent block replication within the specified controlled design, not a representative field population.','',
 '| Allowance/context | Comparator | Comparator replaces, joint does not | Joint replaces, comparator does not |','|---:|---|---:|---:|']
for r in C[C.metric=='replacement_discordance'].itertuples():lines.append(f'| {r.quota} | {names[r.control]} | {int(r.lost)} | {int(r.gained)} |')
lines+=['','The larger-allowance returned-policy comparisons retain fallback on unsuccessful contracts. Reduced transmission can arise by discarding partially sent large records. It is therefore a resource/service tradeoff, not faster delivery of an identical completed workload.','',
 '| Method | Deployment payload reduction | Interface-byte reduction | Deadline failures | Reactive deadline failures |','|---|---:|---:|---:|---:|']
for r in A['policy']:lines.append(f"| {names[r['method']]} | {r['payload_saving_pct']:.2f}% | {r['wire_saving_pct']:.2f}% | {r['failures']:.4f} | {r['reactive_failures']:.4f} |")
lines+=['','Full paired intervals are in `policy_comparison.csv`. The following size table makes the service cost visible; the marginal context constraint does not impose the same guarantee for every size subgroup.','',
 '| Allowance/context | Method | Record size (KiB) | Requests | Failure fraction |','|---:|---|---:|---:|---:|']
for r in Z.itertuples():lines.append(f'| {r.quota} | {names[r.method]} | {r.chunks*4} | {r.n} | {r.failure_fraction:.4f} |')
lines+=['','The frozen primary analysis accidentally retains the paced-study size labels. `service_analysis.py` reconstructs all actual sizes without changing any decision or prospective result. Use `deployment_sizes_corrected.csv` and `size_summary_corrected.csv`; `ANALYSIS_CORRECTION.md` documents the correction, and the original incomplete outputs remain archived. Corrected totals reconcile exactly to all context-level records and failures.','',
 '## Actual use of the four paths','',
 '| Allowance/context | Method | Path 1 TX share | Path 2 | Path 3 | Path 4 |','|---:|---|---:|---:|---:|---:|']
for (quota,method),g in PX.groupby(['quota','method']):
 t=g.groupby('path').tx_bytes.sum();shares=t/t.sum()
 lines.append(f"| {quota} | {names[method]} | "+' | '.join(f'{100*shares[p]:.2f}%' for p in ['p1','p2','p3','p4'])+' |')
lines+=['','These are data-interface counters, including protocol overhead. Socket checks additionally verify four distinct address pairs and absence of TCP fallback. Active use does not prove scheduler optimality, independent WAN behavior or four-host physical scalability.','',
 '## Immediate operation, renewal and evidence lifetime','',
 '| Allowance/context | Method | Job difference versus immediate reactive, adjusted CI (s) |','|---:|---|---:|']
for r in A['immediate']:lines.append(f"| {r['quota']} | {names[r['method']]} | {r['job_difference']:.3f} [{r['lo']:.3f}, {r['hi']:.3f}] |")
lines+=['','The executed jobs contain 128 records. The nominal repayment gate assumes 6000 remaining records and does not guarantee wall-time or byte repayment. Exploratory break-even ratios in `lifetime_diagnostics.csv` use means over all contracts and paired block bootstrap intervals, retain nonpositive-saving cases as infinite, and assume a compatible future law. They are not observed long-job savings or individual-contract guarantees.','',
 f"Standing evidence and topology setup cost a mean {D.historical_wall.mean():.3f} s per contract. Full renewal adds this measured expense to every method, including immediate reactive. Thus paired absolute differences are unchanged, but percentage savings shrink. Renewal is a second ledger for these same contracts, not another independent population. Guest boot is common testbed preparation outside per-job measurement.",'',
 '## Scope, prior results and reconstruction','',
 'The complete earlier 48-block paced study is retained: acquisition time fell by 13.0–17.6% with matched replacements, but the eight-path complete-job contrast against priced marginal remained inconclusive. Almost all payload used its primary path. This active-path follow-up changes the workload, pipeline and historical prefix, so it is not a controlled attribution of the improvement to any one of those changes.','',
 'Development included an eight-path case with doubled payload that did not qualify its baseline. That failure is retained; because payload also changed, it does not establish that eight paths alone cause failure. Confirmation is limited to the four-path regime specified before these forty contracts.','',
 f"Recorded-state reconstruction is **{A['integrity']}** over {A['episodes']:,} episodes, {A['calls']:,} calls, {A['confidence_states']:,} confidence states and {A['structural_stops']:,} structural stops, with {len(A['transport_errors'])} recorded transport errors. Reconstruction verifies raw ACK outcomes, workload indices, controller records, resource ledgers, subflow addresses and decision gates. It reuses frozen mathematical routines and is not an independent implementation of those bounds.",'',
 'The transport uses genuine Linux MPTCP in a QEMU TCG guest with virtual links on one host. It does not measure independent physical WANs or native-hardware throughput. Persistent runtime state and unobserved drift can violate independence and transfer assumptions, so physical certificates remain nominal. Configuration fingerprints and expiry checks establish evidence bookkeeping, not an empirical reliability guarantee.','',
 'Reconstruct with `python mptcp_active_paths/analyze.py`, then `service_analysis.py`, `lifetime_analysis.py` and `make_report.py`. The raw archive and public frozen source identify all dependencies and preserve every pilot and confirmation block. The experiment adds empirical evidence, not a new MPTCP scheduler, RL method or general mathematical theorem.','']
RN=pd.read_csv(P/'renewal_diagnostics.csv')
lines+=['','## Renewal and stopping decomposition','',
 '| Control | Endpoint | Saving with routine evidence | Saving with full renewal |','|---|---|---:|---:|']
for r in RN.itertuples():lines.append(f'| {names[r.control]} | {r.metric} | {100*r.observed_saving_at_no_renewal:.2f}% | {100*r.observed_saving_at_full_renewal:.2f}% |')
lines+=['','The exploratory renewal-frequency boundary and its assumptions are in `OPERATIONAL_DIAGNOSTICS.md` and `renewal_diagnostics.csv`; this experiment does not estimate a real field renewal rate. Run `operational_diagnostics.py` before generating this report.','',
 '| Allowance/context | Method | Terminal reason | Workflows | Mean charged acquisition (s) |','|---:|---|---|---:|---:|']
for r in pd.read_csv(P/'stopping_reasons.csv').itertuples():lines.append(f'| {r.quota} | {names[r.method]} | {r.reason} | {r.workflows} | {r.mean_acquisition_seconds:.3f} |')
lines+=['','## Exploratory measured break-even ratios','',
 '| Method | Resource | Remaining-record crossing | Descriptive bootstrap interval |','|---|---|---:|---|']
def num(x):return f'{x:,.0f}' if pd.notna(x) and abs(x)!=float('inf') else 'unbounded'
for r in pd.read_csv(P/'lifetime_diagnostics.csv').itertuples():lines.append(f'| {names[r.method]} | {r.metric} | {num(r.crossing_records)} | [{num(r.bootstrap_low)}, {num(r.bootstrap_high)}] |')
lines+=['','These are ratios of mean incremental nondeployment expenditure to mean per-record deployment saving, retaining every returned policy. They are separate from the nominal repayment gate and are not guarantees for individual contracts or an observed future evidence lifetime. The bootstrap keeps nonpositive-saving draws as unbounded.','']
(P/'RESULTS.md').write_text('\n'.join(lines));shutil.copy2(P/'RESULTS.md',P.parent/'output/MPTCP_ACTIVE_PATH_RESULTS.md')
print('Report written; all frozen criteria pass:',A['all_criteria_pass'])
