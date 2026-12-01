"""All-attempt analysis of frozen revision-2 experiments; paired by seed block."""
from pathlib import Path
import json,numpy as np,pandas as pd
from scipy.stats import t,beta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from acquisition_v2 import OUT,ROOT,envs
A=OUT/'analysis';A.mkdir(exist_ok=True)

def interval(x,alpha=.05):
 x=np.asarray(x,float);m=x.mean();r=t.ppf(1-alpha/2,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x));return [float(m-r),float(m+r)]

def frame(split):
 rows=[]
 for p in sorted((OUT/split).glob('*.json')):
  d=json.loads(p.read_text());rows.append({k:v for k,v in d.items() if k not in ['trace','env','expiry_excess','costs','weights']})
 return pd.DataFrame(rows)

def simulation():
 pd.DataFrame(envs()).to_csv(A/'environment_design.csv',index=False)
 result={}
 for split in ['matched','resolution','domain']:
  f=frame(split);f.to_csv(A/(split+'_all.csv'),index=False)
  keys=['target','method'] if split=='matched' else ['method','resolution'] if split=='resolution' else ['environment','L','method']
  g=f.groupby(keys).agg(n=('seed','size'),admitted=('admitted','sum'),success=('success','sum'),optional=('optional','mean'),cpu=('cpu','mean'),paid=('paid','mean'),total=('total','mean'),excess=('conditional_excess','mean'),repairs=('forced_batches','sum'));g.to_csv(A/(split+'_summary.csv'));result[split]=g.reset_index().to_dict('records')
  if split=='matched':
   contrast=[]
   for a,m,metric in [(.2,'direct','optional'),(.2,'variance','optional'),(.25,'forecast','success')]:
    q=f[f.target==a].pivot(index='seed',columns='method',values=metric).astype(float);diff=q.repair-q[m]
    if metric=='success':
     rng=np.random.default_rng(94702);v=diff.to_numpy();boot=v[rng.integers(len(v),size=(20000,len(v)))].mean(1);iv=np.quantile(boot,[.05/6,1-.05/6]).tolist()
    else:iv=interval(diff,.05/3)
    contrast.append(dict(target=a,comparison='repair-'+m,metric=metric,n=len(diff),mean=float(diff.mean()),lower=iv[0],upper=iv[1],all_equal=bool((diff==0).all())))
   pd.DataFrame(contrast).to_csv(A/'primary_contrasts.csv',index=False);result['contrasts']=contrast
   expiry=[]
   for (target,method),z in f.groupby(['target','method']):
    for frac in [.1,.25,.5,1.]:
     x=z.optional+z.cpu/.002-frac*z.L*z.true_gain*z.success
     expiry.append(dict(target=target,method=method,fraction=frac,mean_excess=float(x.mean()),lower=interval(x)[0],upper=interval(x)[1],unrepaid=int((x>0).sum()),n=len(z)))
   pd.DataFrame(expiry).to_csv(A/'expiry.csv',index=False)
  if split=='domain':
   # Equal prespecified cell weights, cluster at the independent seed block.
   f['excess_per_round']=(f.conditional_excess+f.cpu/.002)/f.L
   rows=[]
   for h,z in f.groupby('L'):
    p=z.groupby(['seed','method']).excess_per_round.mean().unstack()
    for m in ['forecast','variance','variance_ungated','direct','target']:
     diff=p.repair-p[m];iv=interval(diff);rows.append(dict(horizon=h,comparison='repair-'+m,mean=float(diff.mean()),lower=iv[0],upper=iv[1],blocks=len(diff)))
   for h,z in f.groupby('L'):
    p=z.groupby(['seed','method']).excess_per_round.mean().unstack();diff=p['variance']-p['variance_ungated'];iv=interval(diff);rows.append(dict(horizon=h,comparison='variance-variance_ungated',mean=float(diff.mean()),lower=iv[0],upper=iv[1],blocks=len(diff)))
   pd.DataFrame(rows).to_csv(A/'domain_block_contrasts.csv',index=False);result['domain_contrasts']=rows
   aggregate=f.groupby(['L','method']).agg(endpoints=('seed','size'),admissions=('admitted','sum'),successes=('success','sum'),excess=('excess_per_round','mean'),optional=('optional','mean'),cpu=('cpu','mean'));aggregate.to_csv(A/'domain_aggregate.csv');result['domain_aggregate']=aggregate.reset_index().to_dict('records')
   # Prespecified risk-factor slices; descriptive, retaining all other factor levels.
   lookup={e['id']:e for e in envs()};g=f.copy();g['baseline_risk']=g.environment.map(lambda x:lookup[x.split('_')[0]]['b'][0]);g['probe_risk']=g.environment.map(lambda x:lookup[x.split('_')[0]]['q'][0]);slices=[]
   for (h,b,q),z in g.groupby(['L','baseline_risk','probe_risk']):
    p=z.groupby(['seed','method']).excess_per_round.mean().unstack();diff=p['variance']-p['direct'];iv=interval(diff)
    slices.append(dict(horizon=h,baseline_risk=b,first_probe_risk=q,max_target_risk=.8*b+.2*(q+.08),variance_successes=int(z[z.method=='variance'].success.sum()),direct_successes=int(z[z.method=='direct'].success.sum()),endpoints_per_method=len(z[z.method=='variance']),variance_excess=float(p['variance'].mean()),variance_minus_direct=float(diff.mean()),lower=iv[0],upper=iv[1],blocks=len(diff)))
   pd.DataFrame(slices).to_csv(A/'domain_risk_slices.csv',index=False)
   # Explicit descriptive decision map, not an adaptive method selection result.
   order=['repair','forecast','variance','direct','target','variance_ungated'];fig,ax=plt.subplots(1,2,figsize=(12,5),constrained_layout=True)
   for axis,(h,z) in zip(ax,f.groupby('L')):
    p=z.groupby(['environment','method']).excess_per_round.mean().unstack()[order];vals=p.to_numpy();lim=max(.01,np.quantile(abs(vals),.95));im=axis.imshow(vals,aspect='auto',cmap='RdBu_r',vmin=-lim,vmax=lim);axis.set_xticks(range(len(order)),['Repair','Forecast','Variance','Direct','Target','No gate'],rotation=40,ha='right');axis.set_yticks(np.arange(0,len(p),4),[x.split('_')[0] for x in p.index[::4]]);axis.set_title(f'{int(h):,} remaining rounds');axis.set_ylabel('Prespecified environment');fig.colorbar(im,ax=axis,label='Mean excess cost per round vs reactive')
   fig.savefig(ROOT/'figures/revision2_domain.pdf');fig.savefig(ROOT/'figures/revision2_domain.png',dpi=150);plt.close(fig)
 (A/'simulation_results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ['domain']},indent=2))

def physical():
 files=sorted((OUT/'contention').glob('11*_*.json'));assert len(files)==24, 'Physical panel incomplete';rows=[];raw=[];rng=np.random.default_rng(94701)
 for p in files:
  d=json.loads(p.read_text());cfg=d['condition'];dep=d['deployments'];gain=(dep['reactive']['loop_wall']-dep['target']['loop_wall'])/600;raw.append(dict(seed=d['seed'],condition=cfg,gain=gain,reactive_ms=dep['reactive']['loop_wall']/600*1000,target_ms=dep['target']['loop_wall']/600*1000,reactive_inner_ms=dep['reactive']['mean_seconds']*1000,target_inner_ms=dep['target']['mean_seconds']*1000,reactive_fail=dep['reactive']['failures']/600,target_fail=dep['target']['failures']/600))
  for m in d['methods']:
   rows.append(dict(seed=d['seed'],condition=cfg,method=m['method'],admitted=m['admitted'],success=m['success'],optional=m['extra_wall'],compute=m['cpu'],all_acquisition=m['standing_wall']+m['extra_wall']+m['cpu'],gain=gain if m['success'] else 0.,paired_gain=gain,job600=d['initialization']+m['standing_wall']+m['extra_wall']+m['cpu']+dep['target' if m['success'] else 'reactive']['loop_wall'],reactive_job600=d['initialization']+m['standing_wall']+dep['reactive']['loop_wall'],risk_nominal=True))
 f=pd.DataFrame(rows);f.to_csv(A/'physical_all.csv',index=False);pd.DataFrame(raw).to_csv(A/'physical_deployment.csv',index=False);summaries=[]
 for (cfg,m),z in f.groupby(['condition','method']):
  n=len(z);assert n==12 and z.seed.nunique()==12;ix=rng.integers(n,size=(20000,n));acq=(z.optional+z.compute).to_numpy();gain=z.gain.to_numpy();num=acq[ix].mean(1);den=gain[ix].mean(1);rat=np.divide(num,den,out=np.full(len(den),np.inf),where=den>0);sortedrat=np.sort(rat);quant=lambda v:float(sortedrat[min(len(rat)-1,int(v*len(rat)))])
  summaries.append(dict(condition=cfg,method=m,n=n,admissions=int(z.admitted.sum()),successes=int(z.success.sum()),optional_seconds=float(z.optional.mean()),compute_seconds=float(z.compute.mean()),job600=float(z.job600.mean()),reactive_job600=float(z.reactive_job600.mean()),gain_ms=float(z.gain.mean()*1000),crossing=float(acq.mean()/gain.mean()) if gain.mean()>0 else None,crossing_low=quant(.025),crossing_high=quant(.975),unbounded_bootstrap=int((den<=0).sum()),excess_600=float(acq.mean()-600*gain.mean()),excess_60000=float(acq.mean()-60000*gain.mean())))
 pd.DataFrame(summaries).to_csv(A/'physical_summary.csv',index=False)
 safe=[{k:(None if isinstance(v,float) and not np.isfinite(v) else v) for k,v in z.items()} for z in summaries]
 for z,raw_z in zip(safe,summaries):
  z['crossing_low_unbounded']=not np.isfinite(raw_z['crossing_low']);z['crossing_high_unbounded']=not np.isfinite(raw_z['crossing_high'])
 (A/'physical_results.json').write_text(json.dumps(safe,indent=2,allow_nan=False));print(json.dumps(safe,indent=2,allow_nan=False))
 for cfg,z in pd.DataFrame(raw).groupby('condition'):
  print('paired deployment',cfg,'gain_ms',z.gain.mean()*1000,'interval_ms',np.array(interval(z.gain))*1000,'failures',z[['reactive_fail','target_fail']].mean().to_dict())
if __name__=='__main__':
 import sys
 if '--physical' in sys.argv:physical()
 else:simulation()
