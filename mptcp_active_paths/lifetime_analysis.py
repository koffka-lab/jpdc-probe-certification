"""Exploratory measured break-even diagnostics; not a frozen success criterion.

Ratios use averages over all workflows, including fallback. A paired block
bootstrap retains nonpositive savings as infinite, rather than deleting them.
"""
from pathlib import Path
import json
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;D=pd.read_csv(P/'outcomes.csv')
rng=np.random.default_rng(11052026);res=[]
def ratio(expense,saving):
 return np.divide(np.maximum(expense,0),saving,out=np.full_like(np.asarray(expense,float),np.inf),where=np.asarray(saving)>0)
for paths in [4]:
 ref=D[(D.paths==paths)&(D.method=='immediate')].set_index('block').sort_index()
 for method in ['joint','guard256','priced_marginal_pure']:
  x=D[(D.paths==paths)&(D.quota==6144)&(D.method==method)].set_index('block').sort_index();assert list(x.index)==list(ref.index)
  for metric in ['wall','interface_bytes']:
   if metric=='wall':
    # Complete deployment request time includes RPC and processing, not only
    # guest elapsed episodes. Raw records provide that measured partition.
    full=[];base=[]
    import gzip
    for block in x.index:
     b=json.loads(gzip.decompress((P/'records'/f'{block:03d}.json.gz').read_bytes()));ep=next(e for e in b['epochs'] if e['e']['paths']==paths)
     a=next(r for r in ep['runs'] if r['method']==method and r['quota']==6144);z=next(r for r in ep['runs'] if r['method']=='immediate')
     full.append(sum(c['host_wall'] for c in a.get('deployment',[])));base.append(sum(c['host_wall'] for c in z.get('deployment',[])))
    full=np.array(full);base=np.array(base)
    saved=(base-full)/128;expense=(x.complete_job_wall.values-full)-(ref.complete_job_wall.values-base)
   else:
    saved=(ref.deployment_episode_bytes.values-x.deployment_episode_bytes.values)/128
    expense=(x.job_bytes.values-x.deployment_episode_bytes.values)-(ref.job_bytes.values-ref.deployment_episode_bytes.values)
   ix=rng.integers(0,len(x),(10000,len(x)));rr=ratio(expense[ix].mean(1),saved[ix].mean(1));q=np.quantile(rr,[.025,.975],method='inverted_cdf')
   res.append(dict(paths=paths,method=method,metric=metric,mean_extra_overhead=float(expense.mean()),mean_saving_per_record=float(saved.mean()),
    crossing_records=float(ratio(expense.mean(),saved.mean())),bootstrap_low=float(q[0]),bootstrap_high=float(q[1]),nonpositive_saving_fraction=float(np.mean(saved[ix].mean(1)<=0))))
pd.DataFrame(res).to_csv(P/'lifetime_diagnostics.csv',index=False)
(P/'lifetime_diagnostics.json').write_text(json.dumps(dict(status='exploratory',bootstrap_replicates=10000,results=res),indent=2))
print(pd.DataFrame(res).to_string(index=False))
