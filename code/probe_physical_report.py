"""Report every physical contract, including failed replacement attempts."""
from pathlib import Path
import json
import numpy as np,pandas as pd
from audit_design import AOUT
ROOT=AOUT.parent.parent;OUT=AOUT/'physical'
def main():
 rows=[];tails=[]
 for p in sorted(OUT.glob('result_*.json')):
  d=json.loads(p.read_text());rows.append({k:v for k,v in d.items() if k not in ['trace','records','policy','selected_alpha','order']})
  z=pd.read_csv(OUT/f'audit_{d["seed"]}_{d["workflow"]}.csv');t=z.total_seconds.to_numpy();r=z.reset_seconds.to_numpy();q=np.quantile(t,.95);tails.append(dict(seed=d['seed'],method=d['workflow'],rounds=len(z),mean=t.mean(),p95=q,p99=np.quantile(t,.99),maximum=t.max(),conditional_mean_above_p95=t[t>=q].mean(),reset_p99=np.quantile(r,.99),nominal_admitted=d['admitted']))
 f=pd.DataFrame(rows);f.to_csv(OUT/'summary.csv',index=False);pd.DataFrame(tails).to_csv(OUT/'latency_tail.csv',index=False)
 g=f.groupby('workflow').agg(n=('seed','size'),admitted=('admitted','sum'),success=('success','sum'),optional_wait=('extra','mean'),standing_wall=('standing_wall','mean'),extra_wall=('extra_wall','mean'),audit_wall=('acquisition_wall','mean'),job_wall=('job_seconds','mean'),worker_cpu=('worker_cpu','mean'),bytes=('acquisition_bytes','mean'),controller=('cpu_seconds','mean'),deployment_failures=('training_failure','sum'),deployment_rounds=('training_rounds','sum'))
 g.to_csv(OUT/'means.csv');lines=[]
 names={'design':'Probe design','direct_plausible':'Plausible direct','reactive':'Reactive','target_probe':'Target probe','target_direct_plausible':'Target direct'}
 for name in names:
  r=g.loc[name];lines.append(f'{names[name]} & {int(r.admitted)}/{int(r.n)} & {r.extra_wall:.2f} & {r.job_wall:.2f} & {r.worker_cpu:.2f} & {r.bytes/1e9:.2f}'+r' \\')
 (ROOT/'manuscript/probe_physical_table.tex').write_text('\n'.join(lines)+'\n');print(g.to_string());print(pd.DataFrame(tails).groupby('method').mean(numeric_only=True).to_string())
if __name__=='__main__':main()
