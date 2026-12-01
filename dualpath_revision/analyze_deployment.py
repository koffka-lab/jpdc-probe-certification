import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import json,gzip
import numpy as np,pandas as pd
from scipy.stats import t
from study import environment
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from analyze import expected,interval
P=Path(__file__).resolve().parent
files=sorted((P/'deployments').glob('*.json.gz'));assert len(files)==40
rows=[];checks=0
for f in files:
    for r in json.loads(gzip.decompress(f.read_bytes())):
        e=environment(r['block'],r['mode']);e['seed']+=300000000
        for x in r['calls']:
            for k,y in expected(e,x).items():assert x[k]==y
            checks+=1
        assert sum(x['n'] for x in r['calls'])==1024
        rows.append({k:v for k,v in r.items() if k!='calls'})
d=pd.DataFrame(rows);d['mode']=d['mode'].map({0:'routine',1:'renewal'});d['backup_MiB_per_round']=d.backup_bytes/2**20/d['rounds'];d['failure_rate']=d.failures/d['rounds'];d.to_csv(P/'deployment_outcomes.csv',index=False)
summary=d.groupby(['mode','policy'])[['backup_MiB_per_round','failure_rate','wall']].mean().reset_index()
contrasts=[]
for mode in ['routine','renewal']:
    a=d[(d['mode']==mode)&(d.policy=='target')].set_index('block');b=d[(d['mode']==mode)&(d.policy=='reactive')].set_index('block')
    m,lo,hi=interval(a.backup_MiB_per_round-b.backup_MiB_per_round,contrasts=2)
    contrasts.append(dict(mode=mode,difference_MiB_per_round=m,lo=lo,hi=hi,saving_pct=float(100*(1-a.backup_MiB_per_round.mean()/b.backup_MiB_per_round.mean())),target_failure_rate=float(a.failure_rate.mean()),reactive_failure_rate=float(b.failure_rate.mean())))
acq=pd.read_csv(P/'outcomes.csv');mapped=[]
for r in acq.itertuples():
    z=d[(d.block==r.block)&(d['mode']==r.mode)].set_index('policy');policy='target' if r.success else 'reactive'
    chosen=float(z.loc[policy,'backup_bytes']/2**20);base=float(z.loc['reactive','backup_bytes']/2**20)
    mapped.append(dict(block=r.block,mode=r.mode,quota=r.quota,method=r.method,success=r.success,
      short_job_backup_MiB=r.new_backup_MiB+chosen,immediate_reactive_backup_MiB=r.renewed_backup_MiB+base,
      difference_vs_immediate=r.new_backup_MiB+chosen-r.renewed_backup_MiB-base,
      optional_acquisition_backup_MiB=r.backup_MiB,new_acquisition_backup_MiB=r.new_backup_MiB,saving_per_round=float(z.loc['reactive','backup_MiB_per_round']-z.loc['target','backup_MiB_per_round']) if r.success else 0.))
jobs=pd.DataFrame(mapped);jobs.to_csv(P/'short_jobs.csv',index=False)
cross=[]
for (mode,quota,method),g in jobs.groupby(['mode','quota','method']):
    saving=g.saving_per_round.mean();ac=g.new_acquisition_backup_MiB.mean()
    optional=g.optional_acquisition_backup_MiB.mean()
    bs=np.random.default_rng(921999).integers(0,len(g),(5000,len(g)))
    sv=g.saving_per_round.to_numpy()[bs].mean(1);op=g.optional_acquisition_backup_MiB.to_numpy()[bs].mean(1)
    ratio=np.divide(op,sv,out=np.full_like(op,np.inf),where=sv>0)
    cross.append(dict(mode=mode,quota=int(quota),method=method,mean_job_difference=float(g.difference_vs_immediate.mean()),
                      crossing_vs_immediate_rounds=float(optional/saving) if saving>0 else None,
                      crossing_lo=float(np.quantile(ratio,.025)) if saving>0 else None,
                      crossing_hi=float(np.quantile(ratio,.975)) if saving>0 else None,
                      repay_all_new_outlay_rounds=float(ac/saving) if saving>0 else None))
result=dict(status='PASS',blocks=40,policy_runs=len(d),rounds=int(d['rounds'].sum()),validated_calls=checks,
            summary=summary.to_dict('records'),contrasts=contrasts,short_jobs=cross,
            crossing_definition='Paired crossing uses mean optional acquisition divided by mean successful-replacement-weighted saving; common required renewal is charged to both strategies and cancels from their difference. Repay-all-new-outlay additionally includes renewal in the numerator. Both are conditional ratios of averages, not per-contract guarantees.')
(P/'deployment_analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
