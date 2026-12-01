from pathlib import Path
import json,gzip
import pandas as pd
P=Path(__file__).resolve().parent
S=pd.read_csv(P/'snapshot_summary.csv');C=pd.read_csv(P/'contrasts.csv');M=pd.read_csv(P/'mission_summary.csv');MC=pd.read_csv(P/'mission_contrasts.csv');V=json.loads((P/'validation.json').read_text())
assert V['status']=='PASS'
names={'joint':'Joint completion','guard256':'Guard 256','priced_marginal':'Priced marginal','skip_small':'Skip small','immediate':'Immediate high'}
law={'benign':'Benign','near_binding':'Challenging'}
rows=['# Energy-aware routing: complete application results','',
'This is a finite-battery simulation using illustrative normalized energy units. It does not measure radio power or establish a new routing protocol. The unchanged qualification logic is combined with shared relay-energy guards, low-to-medium-to-high path transitions and charged evidence renewal.','',
'The protocol and implementation were frozen before 60 new contracts: [freeze commit](https://github.com/koffka-lab/jpdc-probe-certification/commit/347e25456ce8bf216bd2cefcd4600d65a54a368e). There are 600 qualification workflows and 240 depletion missions. The latter use the first 24 contracts and are not another independent population. All 4 development pilots and the pre-freeze event-handling repair remain archived.','',
'## Findings','',
'In challenging qualification snapshots at the constrained allowance, joint completion reduces additional acquisition energy by 28.94% against Guard 256 and 26.08% against priced marginal. Adjusted paired intervals exclude zero. Charging baseline renewal reduces these savings to 2.24% and 1.95%. At the larger allowance, the corresponding acquisition saving is about 3.41%, with identical replacement outcomes.','',
'At the same constrained allowance, all three investigators obtain 27 of 30 benign replacements. Blanket skipping obtains none of these replacements. The joint rule loses no replacement obtained by either primary control in any snapshot cell. This does not mean every replacement is worth acquiring in a finite-battery mission. In these missions, immediate high-path operation delivers more requests on average than the investigated alternatives because acquisition and renewal consume limited energy. No universal lifetime or energy-per-delivery improvement is established.','',
'## Qualification snapshots','',
'Each law contains 30 contracts, balanced across low and medium candidate paths. Snapshot batteries are scaled by 100 so the primary comparison isolates qualification cost; depletion missions use the unscaled batteries. Acquisition includes controller time at the declared one-energy-unit-per-host-CPU-second tariff. This is not calibrated device power.','',
'| Law | Allowance/context | Method | Replacements | Additional energy | With renewed baseline |','|---|---:|---|---:|---:|---:|']
for r in S.itertuples():rows.append(f'| {law[r.law]} | {r.quota} | {names[r.method]} | {r.replacements}/{r.n} | {r.additional_energy:.3f} | {r.renewed_acquisition:.3f} |')
rows+=['','Differences below are joint minus control. Student intervals use paired contracts and allocate 0.05 across eight comparisons per endpoint. A statistically detectable processing difference can be operationally negligible.','',
'| Law | Allowance | Control | Endpoint | Difference [adjusted 95% interval] | Reduction | Lost / gained replacements |','|---|---:|---|---|---:|---:|---:|']
for r in C.itertuples():rows.append(f'| {law[r.law]} | {r.quota} | {names[r.control]} | {r.metric} | {r.difference:.3f} [{r.lo:.3f}, {r.hi:.3f}] | {r.saving_pct:.3f}% | {r.lost} / {r.gained} |')
rows+=['','## Battery-depletion missions','',
'Each method faces 16000 requested packets, but protected service stops when the high fallback cannot be funded or its required baseline cannot be renewed. Unserved requests remain counted. Low and medium paths are retired at a bottleneck relay reserve; external traffic can subsequently exhaust their nodes. Expired or retired-candidate certificates cannot authorize deployment.','',
'| Law | Allowance | Method | Delivered | Attempted | Low / medium / high packets | Audit energy | Renewal energy | Service energy / delivered |','|---|---:|---|---:|---:|---|---:|---:|---:|']
for r in M.itertuples():rows.append(f'| {law[r.law]} | {r.quota} | {names[r.method]} | {r.delivered:.2f} | {r.attempted:.2f} | {r.low_packets:.1f} / {r.medium_packets:.1f} / {r.high_packets:.1f} | {r.audit_energy:.2f} | {r.baseline_energy:.2f} | {r.service_energy/r.delivered:.3f} |')
rows+=['','Service energy per delivered request is a ratio of means and includes baseline, audits, telemetry, deployment and controller accounting; background energy is separate. The full total-energy ledger is in mission_summary.csv. Paired mission intervals in mission_contrasts.csv are descriptive and adjusted across sixteen comparisons per endpoint. Replacement counts are endogenous to battery-triggered epochs and must not be interpreted as matched admission populations.','',
'| Law | Allowance | Comparator | Joint-minus-control delivered requests [adjusted interval] |','|---|---:|---|---:|']
for r in MC[MC.metric=='delivered'].itertuples():rows.append(f'| {law[r.law]} | {r.quota} | {names[r.control]} | {r.difference:.2f} [{r.lo:.2f}, {r.hi:.2f}] |')
first=json.loads(gzip.decompress((P/'records/000.json.gz').read_bytes()));ex=next(r for r in first['missions'] if r['method']=='joint' and r['quota']==192)
rows+=['','## Example transition trace','',
'The first prespecified contract, joint rule, allowance 192, provides an illustration; it is not selected for best performance.','',
'| Packet opportunity | Event | Candidate |','|---:|---|---|']
for e in ex['events']:rows.append(f"| {e['packet']} | {e['event']} | { {0:'low',1:'medium',None:'high fallback only'}.get(e.get('candidate'),'none')} |")
rows+=['',f"Recorded packet routing totals are {ex['routes']} for low, medium and high paths, respectively. Service ends after {ex['attempted']} attempts with reason `{ex['reason']}`. The raw records retain every relay's initial and final energy and each acquisition epoch.",'',
'## Assurance and scope','',
'The per-epoch risk allocation is 0.04/8 and the continuation-cost allocation is 0.005/8; at most eight adaptive epochs are permitted. Stable conditional receipt laws above the reserve threshold, exact energy accounting and isolated path resources are simulation assumptions. Actual battery voltage, interference, mobility, energy harvesting, sleep scheduling and link-layer details are not modeled. The internal generator label near_binding means the harder candidate case; mixture risks are about 0.09–0.11, not asymptotically at 0.15.','',
f"Validation regenerated {V['regenerated_observations']:,} audit observations across {V['reconstructed_acquisitions']:,} acquisitions and verified energy partitions to maximum error {V['max_energy_ledger_error']:.3g}. Every live mission checks per-relay launch reserves and certificate expiry before transmission. Count/seed/cost reconstruction is independent of the acquisition choice; it does not independently reimplement all bound mathematics.",'',
'The added application establishes a conditional investigation-energy advantage and illustrates why reserve-aware switching alone does not guarantee a lifecycle gain. It complements the measured MPTCP study; it does not turn its nominal physical certificates into a production guarantee.','']
(P/'RESULTS.md').write_text('\n'.join(rows))
# Full per-workflow derived efficiency ratios remain separately available.
D=pd.read_csv(P/'missions.csv');D['service_energy_per_delivered']=D.service_energy/D.delivered.replace(0,float('nan'));D.to_csv(P/'mission_efficiency.csv',index=False)
print('Energy report complete')
