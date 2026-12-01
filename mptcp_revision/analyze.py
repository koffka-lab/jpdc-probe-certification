from pathlib import Path
import json,hashlib,struct
import numpy as np,pandas as pd
from scipy.stats import t
P=Path(__file__).resolve().parent
f=json.loads((P/'FREEZE.json').read_text())
for n,s in f['sha256'].items():assert hashlib.sha256((P/n).read_bytes()).hexdigest()==s,n
files=sorted((P/'records').glob('[0-9][0-9][0-9].json'));assert len(files)==8
rows=[];pathrows=[];negotiation=[]
for f in files:
 b=json.loads(f.read_text());assert len(b['rows'])==24
 for r in b['rows']:
  n=r['paths'];m=r['protocol'];mode=r['condition'];assert r['payload_bytes']==1048576
  assert r['digests_verified']*524288==r['completed_bytes']
  if r['success']:assert r['completed_bytes']==1048576
  if m=='mptcp':
   x=r.get('before_info',{});ad=x.get('addresses',[])
   negotiated=(x.get('subflows')==n and not x.get('fallback',True) and len(set(z['local'] for z in ad))==n and len(set(z['remote'] for z in ad))==n)
   if negotiated:
    assert {z['local'] for z in ad}=={f'10.77.{i}.1' for i in range(1,n+1)}
    assert {z['remote'] for z in ad}=={f'10.77.{i}.2' for i in range(1,n+1)}
   negotiation.append(negotiated)
  tx=rx=backup=0;active=0;surviving_phase=0;counter_window='before_counters' in r
  for i in range(1,n+1):
   name=f'p{i}';before=r.get('before_counters',r['after_counters'])[name];after=r['after_counters'][name]
   delta={k:after[k]-before[k] for k in before};assert min(delta.values())>=0
   tx+=delta['tx_bytes'];rx+=delta['rx_bytes'];backup+=delta['tx_bytes'] if i>1 else 0
   active+=delta['tx_bytes']>4096
   phase=after['tx_bytes']-r.get('mid_counters',r['after_counters'])[name]['tx_bytes']
   if i>1:surviving_phase+=phase
   pathrows.append(dict(block=r['block'],paths=n,protocol=m,condition=mode,path=i,**(delta if counter_window else {k:None for k in delta}),second_phase_tx_bytes=phase if counter_window else None))
  if r['success'] and mode=='fail_primary':assert m=='mptcp' and n>=2 and surviving_phase>524288
  out={k:r.get(k) for k in ['block','paths','protocol','condition','success','completed_bytes','digests_verified','connect_seconds','setup_seconds','transfer_seconds','run_seconds','host_elapsed_seconds','error']}
  if m=='mptcp' and 'after_info' in r:
   raw=bytes.fromhex(r['after_info']['info_hex']);assert len(raw)>=80
   retrans,sent,received,acked=struct.unpack_from('=QQQQ',raw,48)
   out.update(mptcp_bytes_retrans=retrans,mptcp_bytes_sent=sent,mptcp_bytes_received=received,mptcp_bytes_acked=acked)
   if r['success']:assert sent==1048584 and received==64 and acked==1048584
  out.update(tx_bytes=tx if counter_window else None,rx_bytes=rx if counter_window else None,backup_tx_bytes=backup if counter_window else None,active_data_paths=active if counter_window else None,second_phase_survivor_bytes=surviving_phase,
    setup_plus_transfer_seconds=r.get('setup_seconds',0)+r['transfer_seconds'],goodput_Mibit_s=8/(r['transfer_seconds']) if r['success'] else None)
  rows.append(out)
d=pd.DataFrame(rows).sort_values(['block','paths','condition','protocol']);assert len(d)==192
assert not d.duplicated(['block','paths','condition','protocol']).any()
d.to_csv(P/'outcomes.csv',index=False);pd.DataFrame(pathrows).to_csv(P/'path_counters.csv',index=False)
summary=[]
for (n,c,m),g in d.groupby(['paths','condition','protocol']):
 ok=g[g.success];summary.append(dict(paths=int(n),condition=c,protocol=m,n=len(g),successes=int(g.success.sum()),
  transfer_seconds=float(ok.transfer_seconds.mean()) if len(ok) else None,
  setup_plus_transfer_seconds=float(ok.setup_plus_transfer_seconds.mean()) if len(ok) else None,
  transmitted_MiB_observed_windows=float(g.tx_bytes.mean()/2**20),backup_MiB_observed_windows=float(g.backup_tx_bytes.mean()/2**20),counter_windows_missing=int(g.tx_bytes.isna().sum()),
  all_paths_carry_data=int((g.active_data_paths==n).sum())))
contrasts=[]
for (n,c),g in d[d.condition!='fail_primary'].groupby(['paths','condition']):
 a=g[g.protocol=='mptcp'].set_index('block');b=g[g.protocol=='tcp'].set_index('block')
 for endpoint in ['transfer_seconds','setup_plus_transfer_seconds']:
  if not (a.success.all() and b.success.all()):
   contrasts.append(dict(paths=int(n),condition=c,endpoint=endpoint,status='incomplete_matched_population'));continue
  x=a[endpoint]-b[endpoint];half=t.ppf(1-.05/(2*8),7)*x.std(ddof=1)/np.sqrt(8)
  contrasts.append(dict(paths=int(n),condition=c,endpoint=endpoint,status='complete',difference=float(x.mean()),lo=float(x.mean()-half),hi=float(x.mean()+half),saving_pct=float(100*(1-a[endpoint].mean()/b[endpoint].mean()))))
expected=((d.condition!='fail_primary')|((d.protocol=='mptcp')&(d.paths>=2)))
checks=dict(exact_mptcp_negotiation=all(negotiation),all_expected_transfers_complete=bool(d.loc[expected,'success'].all()),
 tcp_and_single_path_fail_after_cut=bool((~d.loc[~expected,'success']).all()),
 fully_negotiated_connections_use_all_paths=bool((d[(d.protocol=='mptcp')&d.active_data_paths.notna()].active_data_paths==d[(d.protocol=='mptcp')&d.active_data_paths.notna()].paths).all()))
result=dict(integrity='PASS',all_protocol_checks_pass=all(checks.values()),blocks=8,transfers=192,mptcp_transfers=96,checks=checks,
 fully_negotiated_mptcp_transfers=int(sum(negotiation)),negotiation_failures=int(96-sum(negotiation)),unmeasured_payload_counter_windows=int(d.tx_bytes.isna().sum()),
 successful_transfers=int(d.success.sum()),failed_transfers=int((~d.success).sum()),digest_verified_payload_MiB=float(d.completed_bytes.sum()/2**20),
 distinct_virtual_links_tested=[1,2,4,8],kernel='6.12.117+deb13-amd64',timing_scope='QEMU TCG virtual execution; not hardware throughput',summary=summary,contrasts=contrasts)
(P/'analysis.json').write_text(json.dumps(result,indent=2));pd.DataFrame(summary).to_csv(P/'summary.csv',index=False);pd.DataFrame(contrasts).to_csv(P/'contrasts.csv',index=False)
print(json.dumps({k:v for k,v in result.items() if k not in ['summary','contrasts']},indent=2))
