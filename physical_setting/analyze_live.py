import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import json,gzip,hashlib,sys
import numpy as np,pandas as pd
from scipy.stats import t,beta
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'optimized_completion'))
import frozen_base as v
from live_tcp import FRAME,CHUNK

def main():
    files=sorted((P/'records').glob('*.json.gz'));assert len(files)==12,len(files)
    rows=[];checks=0;misses=[]
    for path in files:
        z=json.loads(gzip.decompress(path.read_bytes()));e=z['environment'];base=z['baseline']
        assert len(z['runs'])==6
        for x in base+[x for r in z['runs'] for x in r['calls']]:
            c,i,n,start=[x[k] for k in ['c','i','n','start']]
            rng=np.random.default_rng([8709,e['seed'],c,i]);rng.bit_generator.advance(start);u=rng.random(n)
            assert x['j']==int((u<e['p'][c]).sum())
            assert x['k']==int((u<(e['b'][c] if i==0 else e['q'][c])).sum())
            assert x['units']==n+x['j']*(e['costs'][c][i]-1)
            assert x['bytes']==x['units']*FRAME
            assert x['wall']>=x['bytes']/(100*1024*1024)*.99
            checks+=1
        for r in z['runs']:
            zero=np.zeros((8,2),int);s=v.State(zero.copy(),zero.copy(),zero.copy(),np.zeros((8,3)),np.ones((8,3)),np.array(0.),np.zeros(8,int),np.zeros(8,int))
            for dn,dj,dk in r['records']:v.update(s,np.array(dn),np.array(dj),np.array(dk),np.array(e['costs']))
            assert abs(float(s.paid)-r['base']-r['optional'])<1e-7
            assert abs(float(v.target_bounds(s,e['target']).max())-r['risk_upper'])<1e-10
            assert r['optional_bytes']==r['optional']*FRAME
            if r['success']:assert r['risk_upper']<=.15
            rows.append(dict(block=z['block'],quota=r['quota'],method=r['method'],success=r['success'],reason=r['reason'],
                             optional_seconds=r['execution_wall'],optional_MiB=r['optional_bytes']/2**20,
                             fresh_seconds=r['fresh_acquisition_wall'],baseline_seconds=r['baseline_wall'],
                             baseline_MiB=r['baseline_bytes']/2**20,controller_seconds=r['cpu'],
                             worker_cpu=r['optional_worker_cpu'],nominal=r['optional']))
    d=pd.DataFrame(rows);d.to_csv(P/'outcomes.csv',index=False)
    summary=d.groupby(['quota','method']).agg(n=('block','size'),successes=('success','sum'),
                      optional_seconds=('optional_seconds','mean'),optional_MiB=('optional_MiB','mean'),
                      fresh_seconds=('fresh_seconds','mean'),baseline_seconds=('baseline_seconds','mean'),
                      baseline_MiB=('baseline_MiB','mean'),controller_seconds=('controller_seconds','mean'),
                      worker_cpu=('worker_cpu','mean')).reset_index()
    summary.to_csv(P/'summary.csv',index=False);contrasts=[]
    for quota in [192,1536]:
        a=d[(d.quota==quota)&(d.method=='joint')].set_index('block')
        for comp in ['guard256','priced_marginal_pure']:
            b=d[(d.quota==quota)&(d.method==comp)].set_index('block')
            out=dict(quota=quota,comparator=comp,n=len(a),lost=int((b.success&~a.success).sum()),gained=int((a.success&~b.success).sum()))
            for key in ['optional_seconds','optional_MiB','fresh_seconds']:
                diff=a[key]-b[key];half=t.ppf(1-.05/(2*4),len(diff)-1)*diff.std(ddof=1)/np.sqrt(len(diff))
                out.update({key+'_difference':float(diff.mean()),key+'_lo':float(diff.mean()-half),key+'_hi':float(diff.mean()+half),key+'_saving_percent':float(100*(1-a[key].mean()/b[key].mean()))})
            contrasts.append(out)
    pd.DataFrame(contrasts).to_csv(P/'contrasts.csv',index=False)
    result=dict(status='PASS',independent_blocks=12,workflows=len(d),transfer_calls_verified=checks,
                total_physical_payload_GiB=float(sum(json.loads(gzip.decompress(f.read_bytes()))['baseline'][c]['bytes'] for f in files for c in range(8))/2**30+d.optional_MiB.sum()/1024),
                success_lower_95=[dict(quota=int(x.quota),method=x.method,successes=int(x.successes),n=int(x.n),
                                  lower=float(beta.ppf(.05,x.successes,x.n-x.successes+1)) if x.successes else 0.)
                                  for x in summary.itertuples()],
                summary=summary.to_dict('records'),contrasts=contrasts,
                limitations=['Single-host live TCP with application pacing','Injected receipt faults; no natural WAN validation','Nominal gate is not a wall-time repayment guarantee','Twelve blocks do not establish 90% replacement probability','Fresh baseline cost is charged; savings are conditional on evidence validity'])
    (P/'analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
