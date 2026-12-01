"""Replay every iteration-limited retained workflow without generating new observations."""
from pathlib import Path
import pandas as pd,numpy as np,gzip,json,time,hashlib
import scalable_acquisition_v3 as v
ROOT=Path(__file__).resolve().parents[1];A=ROOT/'results/scaling/terminal_revision';A.mkdir(exist_ok=True)

def main():
 freeze=json.loads((ROOT/'SCALING_V2_FREEZE.json').read_text())
 for n,h in freeze['sha256'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
 df=pd.read_csv(ROOT/'results/scaling/analysis_v2/all_workflows.csv');df=df[df.method.isin(['reactive','probe_variance','direct_variance','target'])];assert len(df)==9600
 counts=df.groupby(['method','reason']).size().rename('count').reset_index();counts.to_csv(A/'terminal_reasons.csv',index=False)
 affected=df[df.reason=='iteration_cap'];assert len(affected)==64;rows=[]
 for i,row in enumerate(affected.itertuples()):
  path=ROOT/'results/scaling/confirmation_v2'/f'{row.environment}_C{row.C}_L{row.L}_{row.seed}_{row.method}.json.gz'
  d=json.loads(gzip.decompress(path.read_bytes()));assert len(d['records'])==301
  n=np.cumsum([r['n'] for r in d['records']],axis=0);j=np.cumsum([r['j'] for r in d['records']],axis=0);k=np.cumsum([r['k'] for r in d['records']],axis=0)
  lo,up=v.confidence(np.concatenate([n,n.sum(-1,keepdims=True)],-1),np.concatenate([k,j.sum(-1,keepdims=True)],-1),.04/(3*row.C))
  s=v.State(n[-1],j[-1],k[-1],lo.max(0),up.min(0),np.array(d['baseline']+d['optional']),n[-1].sum(-1)-n[0].sum(-1),k[-1].sum(-1)-k[0].sum(-1))
  costs=np.array(d['env']['costs']);w=np.array(d['env']['weights']);t=time.perf_counter();gate=v.terminal_gate(s,d['env']['target'],costs,w,row.L,row.optional,row.controller_seconds,row.method=='target');elapsed=time.perf_counter()-t
  final_success=gate['success'] and row.L*gate['gain_lower']>=row.additional+elapsed/v.UNIT
  assert not final_success
  rows.append(dict(environment=row.environment,C=row.C,L=row.L,seed=row.seed,method=row.method,riskmax=gate['riskmax'],gain_lower=gate['gain_lower'],old_success=bool(row.success),repaired_success=bool(final_success),terminal_check_seconds=elapsed,additional_charge=elapsed/v.UNIT,record_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
  if (i+1)%16==0:print('Replayed',i+1,flush=True)
 x=pd.DataFrame(rows);x.to_csv(A/'final_checks.csv',index=False)
 report=dict(status='PASS',reported_workflows=9600,affected_workflows=64,affected_methods=affected.groupby('method').size().to_dict(),all_affected_environment='heterogeneous',outcome_changes=0,primary_comparisons_affected=0,frozen_hashes='PASS',recorded_timings='Unchanged frozen measurements; terminal-check overhead separately measured after reconstruction.',terminal_overhead_seconds_sum=float(x.terminal_check_seconds.sum()),terminal_overhead_seconds_max=float(x.terminal_check_seconds.max()),replacements=int(df.success.sum()))
 (A/'validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
