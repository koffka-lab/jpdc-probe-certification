"""Reproduce transport table and validate raw round/connection accounting."""
from pathlib import Path
import json
import numpy as np,pandas as pd
from audit_design import AOUT
ROOT=AOUT.parent.parent;OUT=AOUT/'tcp_variants'
def main():
 f=pd.read_csv(OUT/'summary.csv');assert len(f)==96;rounds=0
 for _,r in f.iterrows():
  key=f'{r.seed}_{r.variant}_{r.padding}_{r.requested_buffer}';d=pd.read_csv(OUT/f'rounds_{key}_{r.method}.csv');assert len(d)==200;rounds+=len(d);assert abs(d.failure.mean()-r.failure)<1e-12;assert int((d.bytes_down+d.bytes_up).sum())==int(r.audit_bytes);assert abs(d.worker_cpu.sum()-r.audit_worker_cpu)<1e-8
 groups=f.groupby(['variant','padding','requested_buffer','method']).mean(numeric_only=True);lines=[]
 for padding in [32768,524288]:
  for buf in [0,65536]:
   for method in ['reactive','target20','probe']:
    r=groups.loc['reno',padding,buf,method];b=groups.loc['bbr',padding,buf,method];name={'reactive':'Reactive','target20':'Target .20','probe':'Probe'}[method];lines.append(f'{padding//1024} / {"default" if buf==0 else "64"} & {name} & {r.failure:.3f} & {b.failure:.3f} & {1000*r.mean_round_seconds:.2f} & {1000*b.mean_round_seconds:.2f}'+r' \\')
 (ROOT/'manuscript/probe_transport_table.tex').write_text('\n'.join(lines)+'\n');endpoints=0;ret=0;maxret=0
 for p in OUT.glob('connections_*.jsonl'):
  expected=p.name.split('_')[2];last={}
  for line in p.read_text().splitlines():
   r=json.loads(line);assert r['variant']==expected
   if 'peer' in r:last[r['pid'],r['fd']]=r
  assert len(last)==18;endpoints+=len(last);ret+=sum(r['total_retrans'] for r in last.values());maxret=max(maxret,max(r['total_retrans'] for r in last.values()))
 checks=dict(configurations=32,rounds=rounds,verified_connected_endpoints=endpoints,cumulative_retransmissions=ret,max_endpoint_retransmissions=maxret,raw_round_accounting='passed',variant_checks='passed',scope='Descriptive single-host factorial; no shaped network bottleneck');(OUT/'validation.json').write_text(json.dumps(checks,indent=2));print(checks)
if __name__=='__main__':main()
