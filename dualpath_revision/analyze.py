import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import json,gzip,sys,hashlib
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import t,beta
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'optimized_completion'))
import frozen_base as v
from transport import FRAME,fingerprint,compatible

def expected(e,x):
    c,i,n,start=[x[k] for k in ['c','i','n','start']];end=start+n;ids=np.arange(start,end)
    u=np.random.default_rng([9102,e['seed'],c,i]).random(end)[ids]
    common=np.random.default_rng([9101,e['seed'],i]).random(end)[ids]
    mix=np.random.default_rng([9103,e['seed'],i]).random(end)[ids]<e['shared']
    rank=np.where(mix,common,u/e['p'][c]);missing=u<e['p'][c]
    early=missing&(rank>=e['q'][c]/e['p'][c]);late=missing&(rank>=e['b'][c]/e['p'][c])
    good=late if i==0 else early;copies=7 if i==0 else 1
    forwarded=(6*early.sum()+late.sum()) if i==0 else early.sum()
    return dict(j=int(missing.sum()),k=int((missing&~good).sum()),primary_bytes=n*FRAME,
                backup_bytes=int(missing.sum())*copies*FRAME,primary_forwarded=int((~missing).sum())*FRAME,
                backup_forwarded=int(forwarded)*FRAME,primary_acks=int((~missing).sum()),backup_acks=int(good.sum()))

def interval(diff,contrasts=8):
    x=np.asarray(diff);m=float(x.mean());half=float(t.ppf(1-.05/(2*contrasts),len(x)-1)*x.std(ddof=1)/np.sqrt(len(x)))
    return m,m-half,m+half

def main():
    files=sorted((P/'records').glob('*.json.gz'));assert len(files)==40,len(files)
    rows=[];calls=0;states=0;coverage=0;ledger_error=0.;renewals=0;physical_bytes=0
    for path in files:
        z=json.loads(gzip.decompress(path.read_bytes()));assert len(z['epochs'])==2
        for ep in z['epochs']:
            e=ep['environment'];assert ep['fingerprint']==fingerprint(e)
            renewals+=bool(ep['stale_rejected']);assert len(ep['runs'])==6
            bas=ep['baseline'];bp=sum(x['primary_bytes'] for x in bas);bb=sum(x['backup_bytes'] for x in bas);bw=sum(x['elapsed'] for x in bas)
            physical_bytes+=bp+bb
            allcalls=bas+[c for r in ep['runs'] for c in r['calls']]
            for x in allcalls:
                for k,y in expected(e,x).items():assert x[k]==y,(path,k,x[k],y)
                calls+=1
            for r in ep['runs']:
                physical_bytes+=r['primary_bytes']+r['backup_bytes']
                zero=np.zeros((8,2),int);s=v.State(zero.copy(),zero.copy(),zero.copy(),np.zeros((8,3)),np.ones((8,3)),np.array(0.),np.zeros(8,int),np.zeros(8,int))
                for dn,dj,dk in r['records']:
                    v.update(s,np.array(dn),np.array(dj),np.array(dk),np.array(e['costs']));states+=1
                    truth=np.array([e['b'],e['q'],e['p']]).T
                    coverage+=bool(np.any((truth<s.lo-1e-8)|(truth>s.up+1e-8)))
                ledger_error=max(ledger_error,abs(float(s.paid)-r['base']-r['optional']))
                assert abs(float(v.target_bounds(s,.4).max())-r['risk_upper'])<1e-10
                assert r['primary_bytes']+r['backup_bytes']==FRAME*r['optional']
                assert r['backup_bytes']==sum(x['backup_bytes'] for x in r['calls'])
                if r['success']:
                    assert r['risk_upper']<=.15 and r['gain_lower']*10*r['quota']*8>=r['optional']+r['cpu']/.002
                renew=ep['mode']=='renewal'
                rows.append(dict(block=z['block'],mode=ep['mode'],quota=r['quota'],method=r['method'],
                   admitted=r['admitted'],success=r['success'],reason=r['reason'],backup_MiB=r['backup_bytes']/2**20,
                   primary_MiB=r['primary_bytes']/2**20,optional_wall=r['wall'],controller=r['cpu'],worker_cpu=r['worker_cpu'],
                   historical_backup_MiB=bb/2**20,historical_primary_MiB=bp/2**20,historical_wall=bw,
                   renewed_backup_MiB=bb/2**20 if renew else 0.,renewed_wall=bw+ep['startup'] if renew else 0.,
                   new_backup_MiB=(r['backup_bytes']+(bb if renew else 0))/2**20,
                   new_wall=r['wall']+(bw if renew else 0)+ep['startup'],
                   full_backup_MiB=(r['backup_bytes']+bb)/2**20,full_wall=r['wall']+bw+ep['startup']))
    assert ledger_error<1e-7 and renewals==40
    d=pd.DataFrame(rows);d.to_csv(P/'outcomes.csv',index=False)
    keys=['backup_MiB','primary_MiB','optional_wall','new_backup_MiB','new_wall','full_backup_MiB','full_wall','controller','worker_cpu','historical_backup_MiB','historical_wall']
    summary=d.groupby(['mode','quota','method'])[keys+['success','admitted']].mean().reset_index()
    summary['n']=40;summary['successes']=(summary.success*40).round().astype(int);summary.to_csv(P/'summary.csv',index=False)
    contrasts=[]
    for mode in ['routine','renewal']:
        for quota in [192,3072]:
            a=d[(d['mode']==mode)&(d.quota==quota)&(d.method=='joint')].set_index('block')
            for comp in ['guard256','priced_marginal_pure']:
                b=d[(d['mode']==mode)&(d.quota==quota)&(d.method==comp)].set_index('block')
                row=dict(mode=mode,quota=quota,comparator=comp,lost=int((b.success&~a.success).sum()),gained=int((a.success&~b.success).sum()))
                for key in keys:
                    m,lo,hi=interval(a[key]-b[key]);row.update({key+'_difference':m,key+'_lo':lo,key+'_hi':hi,key+'_saving_pct':float(100*(1-a[key].mean()/b[key].mean()))})
                contrasts.append(row)
    c=pd.DataFrame(contrasts);c.to_csv(P/'contrasts.csv',index=False)
    success=[]
    for mode in ['routine','renewal']:
        x=d[(d['mode']==mode)&(d.quota==3072)&(d.method=='joint')];k=int(x.success.sum());success.append(dict(mode=mode,n=40,successes=k,simultaneous_lower=float(beta.ppf(.05/2,k,41-k)) if k else 0.))
    warm=c[(c['mode']=='routine')&(c.quota==192)]
    criteria=dict(constrained_backup_saving_at_least_15pct=bool((warm.backup_MiB_saving_pct>=15).all()),
                  constrained_adjusted_backup_intervals_negative=bool((warm.backup_MiB_hi<0).all()),
                  no_lost_replacements=bool((c.lost==0).all()),supported_lower_above_90=all(x['simultaneous_lower']>.90 for x in success))
    # Renewal sensitivity uses block-paired measurements. No unidentified lifetime
    # or chosen renewal rate is treated as observed in deployment.
    sens=[];rng=np.random.default_rng(920999);boot=rng.integers(0,40,(5000,40))
    for quota in [192,3072]:
        for comp in ['guard256','priced_marginal_pure']:
            def arr(mode,method):return d[(d['mode']==mode)&(d.quota==quota)&(d.method==method)].sort_values('block').new_backup_MiB.to_numpy()
            jw,jr=arr('routine','joint'),arr('renewal','joint');cw,cr=arr('routine',comp),arr('renewal',comp)
            for rho in [0.,.01,.05,.10,.25,1.]:
                jc=(1-rho)*jw+rho*jr;cc=(1-rho)*cw+rho*cr
                savings=100*(1-jc[boot].mean(1)/cc[boot].mean(1));m,lo,hi=interval(jc-cc,contrasts=1)
                sens.append(dict(quota=quota,comparator=comp,renewal_frequency=rho,joint_MiB=float(jc.mean()),control_MiB=float(cc.mean()),saving_pct=float(100*(1-jc.mean()/cc.mean())),saving_lo=float(np.quantile(savings,.025)),saving_hi=float(np.quantile(savings,.975)),difference=m,lo=lo,hi=hi))
    pd.DataFrame(sens).to_csv(P/'renewal_sensitivity.csv',index=False)
    # At rho, requirement is D(rho) >= .10*C(rho), linear in rho.
    boundaries=[]
    for comp in ['guard256','priced_marginal_pure']:
        def arr(mode,method):return d[(d['mode']==mode)&(d.quota==192)&(d.method==method)].sort_values('block').new_backup_MiB.to_numpy()
        jw,jr=arr('routine','joint'),arr('renewal','joint');cw,cr=arr('routine',comp),arr('renewal',comp)
        def bound(aw,ar,bw,br):
            g0=.9*bw-aw;g1=.9*br-ar;return np.where(g0<0,0,np.where(g1>=0,1,g0/(g0-g1)))
        point=float(bound(jw.mean(),jr.mean(),cw.mean(),cr.mean()));bs=bound(jw[boot].mean(1),jr[boot].mean(1),cw[boot].mean(1),cr[boot].mean(1))
        boundaries.append(dict(comparator=comp,ten_pct_boundary=point,lo=float(np.quantile(bs,.025)),hi=float(np.quantile(bs,.975))))
    result=dict(integrity='PASS',blocks=40,workflows=len(d),transfer_calls=calls,confidence_states=states,
                ledger_error=ledger_error,confidence_coverage_misses=coverage,stale_caches_rejected=renewals,
                physical_payload_GiB=physical_bytes/2**30,criteria=criteria,overall_pass=all(criteria.values()),success=success,
                renewal_boundaries=boundaries,summary=summary.to_dict('records'),contrasts=contrasts)
    (P/'analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ['summary','contrasts']},indent=2))
if __name__=='__main__':main()
