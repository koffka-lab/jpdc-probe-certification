"""Frozen targeted acquisition extension; no oracle inputs in source decisions.
Risk and gain use inherited simultaneous confidence sequences. All source classes
use the same lattice resolution, per-context strata and cost/fallback guards.
"""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from audit_design import cs, Provider, truth, SETS, AOUT
from itertools import product
from pathlib import Path
import numpy as np, pandas as pd, json, time, argparse, hashlib
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results/revision2';OUT.mkdir(exist_ok=True)

class CellProvider:
 def __init__(self,seed,env):self.seed=seed;self.env=env;self.index=0;self.records=[];self.sim_seconds=0.
 def get(self,source,n=100):
  tick=time.perf_counter();e=self.env;rows=[]
  for c in range(2):
   r=np.random.default_rng([93401,self.seed,self.index,c]);u=r.random((n//2,3));a=(u[:,0]<source[c]).astype(int);missing=u[:,1]<e['p'][c];q=np.array([e['b'][c],e['q'][c]])[a];y=missing&(u[:,2]<q/e['p'][c]);cost=1+missing*(np.array(e['cost'])[a]-1)
   rows.append(dict(c=np.full(n//2,c),macro=a,missing=missing,y=y,cost=cost))
  z={k:np.concatenate([x[k] for x in rows]) for k in rows[0]};self.records.append(z);self.index+=1;self.sim_seconds+=time.perf_counter()-tick;return z
 def save(self,path):np.savez_compressed(path,**{k:np.concatenate([x[k] for x in self.records]) for k in self.records[0]})

def lattice(lo,up,m):
 v=np.linspace(0,1,m);x,y=np.meshgrid(v,v,indexing='ij');return lo+(up-lo)*np.stack([x.ravel(),y.ravel()],axis=1)

def sources(method,lo,res):
 if method=='target':raise ValueError('target handled separately')
 if method=='direct':
  risk=lo[:4].reshape(2,2);a=np.zeros(2);b=np.ones(2)
  for c in range(2):
   z0,z1=risk[c];d=z1-z0
   if d>1e-14:b[c]=np.clip((.15-z0)/d,0,1)
   elif d< -1e-14:a[c]=np.clip((.15-z0)/d,0,1)
  return lattice(a,b,res)
 return lattice(np.zeros(2),np.ones(2),res)

def run(pr,method='repair',target=.2,prior=6000,L=120000,res=21,costs=(4.,2.),weights=(.5,.5),gate=True):
 n=np.zeros(6,int);k=n.copy();lo=np.zeros(6);up=np.ones(6);paid=0.;base=0.;trace=[];fn=np.zeros(2,int);fk=fn.copy();baseline=True;start=time.perf_counter();weights=np.array(weights);costs=np.array(costs);cap=min(.2*L,20000.);success=False;reason='baseline_failed';forced=0;tail_cpu=0
 def acquire(u):
  nonlocal n,k,lo,up,paid
  z=pr.get(u);paid+=float(np.sum(z['cost']))
  missing=z.get('missing',None)
  if missing is None:
   from audit_design import COVERED
   missing=~COVERED[z['h']]
  for c in range(2):
   ii=z['c']==c;n[4+c]+=ii.sum();k[4+c]+=missing[ii].sum()
   for a in range(2):
    ix=ii&(z['macro']==a);n[2*c+a]+=ix.sum();k[2*c+a]+=z['y'][ix].sum()
   if not baseline and method=='target':fn[c]+=ii.sum();fk[c]+=z['y'][ii].sum()
  ll,uu=cs(n,k);lo=np.maximum(lo,ll);up=np.minimum(up,uu)
 for _ in range(prior//100):acquire([0.,0.])
 baseline=False;base=paid;admitted=bool(up[[0,2]].max()<=.15)
 if admitted:
  for step in range(400):
   optional=paid-base;cpu=max(0.,time.perf_counter()-start-pr.sim_seconds);risk=(1-target)*up[[0,2]]+target*up[[1,3]];gainL=float(target*(costs[0]-costs[1])*weights@lo[4:]);gainU=float(target*(costs[0]-costs[1])*weights@up[4:]);risk_test=risk.copy()
   if method=='target':risk_test=np.minimum(risk,cs(fn,fk,.005)[1])
   entry=dict(n=n.tolist(),k=k.tolist(),lo=lo.tolist(),up=up.tolist(),paid=paid,risk=risk.tolist(),gain_lower=gainL,cpu=cpu,fn=fn.tolist(),fk=fk.tolist());trace.append(entry)
   if max(risk_test)<=.15 and (not gate or L*gainL>=optional+cpu/.002):success=True;reason='certified_repaid' if gate else 'risk_only';break
   worst=100*max(costs)
   if optional+worst>cap:reason='cap';break
   if gate and L*gainU<optional+100:reason='economic_futility';break
   if np.any((1-target)*lo[[0,2]]+target*lo[[1,3]]>.15):reason='target_excluded';break
   qh=np.clip((k+.5)/(n+1),lo,up);options=np.array([[target,target]]) if method=='target' else sources(method,lo,res)
   inc=np.stack([50*(1-options[:,0]),50*options[:,0],50*(1-options[:,1]),50*options[:,1],np.full(len(options),50),np.full(len(options),50)],axis=1)
   pu=qh+(up-qh)*np.sqrt((n+1)/(n+inc+1));rn=(1-target)*pu[:,[0,2]]+target*pu[:,[1,3]]
   expense=50*np.sum(1+qh[4:]*(costs[0]-1-(costs[0]-costs[1])*options),axis=1)
   if method.startswith('variance'):
    w=np.tile([1-target,target],2)/2;v=qh[:4]*(1-qh[:4]);score=np.sum(w*w*v*(1/(n[:4]+1)-1/(n[:4]+inc[:,:4]+1)),axis=1)/expense
   else:
    loss=np.maximum(risk-.15,0).sum();score=(loss-np.maximum(rn-.15,0).sum(1))/expense if loss>0 else 1/expense
   best=options[np.argmax(score)].copy()
   # Necessary ceiling diagnostic uses a simultaneous LOWER bound for probe risk.
   # At fixed baseline U, even a probe U reduced to this L cannot pass.
   floor=(1-target)*up[[0,2]]+target*lo[[1,3]]>.15
   if method=='repair' and np.any(floor):best[floor]=0.;forced+=1
   entry.update(source=best.tolist(),ceiling_repair=floor.tolist() if method=='repair' else [False,False]);acquire(best)
  else:reason='iteration_cap'
 cpu=max(0.,time.perf_counter()-start-pr.sim_seconds)
 # Final gate includes all controller work to this point, including the last source search.
 if success and gate and L*gainL < paid-base+cpu/.002:success=False;reason='final_overhead_gate'
 return dict(method=method,target=target,L=L,resolution=res,prior=prior,admitted=admitted,success=success,reason=reason,base=base,optional=paid-base,paid=paid,cpu=cpu,forced_batches=forced,weights=weights.tolist(),costs=costs.tolist(),trace=trace)

def envs():
 rows=[]
 for i,(b,q,ratio,m,w) in enumerate(product([.03,.09],[.30,.50],[1.5,4.],[600,3000],[.5,.05])):
  rows.append(dict(id=f'e{i:02}',b=[b,b],q=[q,min(.6,q+.08)],p=[.65,.65],cost=[2*ratio,2],prior=2*m,weights=[1-w,w]))
 return rows

def finish(pr,d,path,env=None,case='shared'):
 if env is None:p,r,c=truth(case);weights=np.array([.5,.5]);base=float(weights@c[:,0]);gain=float(d['target']*weights@(c[:,0]-c[:,1]));risk=float(np.max((1-d['target'])*r[:,0]+d['target']*r[:,1]))
 else:
  weights=np.array(env['weights']);p=np.array(env['p']);base=float(weights@(1+(env['cost'][0]-1)*p));gain=float(d['target']*(env['cost'][0]-env['cost'][1])*weights@p);risk=float(np.max((1-d['target'])*np.array(env['b'])+d['target']*np.array(env['q'])))
 d.update(target_true_risk=risk,true_gain=gain,baseline_wait=base,total=d['paid']+d['L']*(base-d['success']*gain) if d['admitted'] else d['paid'],conditional_excess=d['optional']-d['L']*gain*d['success'],expiry_excess={str(f):d['optional']-f*d['L']*gain*d['success'] for f in [.1,.25,.5,1.]})
 pr.save(path.with_suffix('.npz'));path.write_text(json.dumps(d));return d

def main(split):
 out=OUT/split;out.mkdir(exist_ok=True);summary=[]
 if split=='development':tasks=[('shared',9500+i,a,m,r) for i in range(2) for a in [.2,.25] for m in ['forecast','repair','variance','direct','target'] for r in [5]]
 elif split=='matched':tasks=[('shared',10000+i,a,m,21) for i in range(60) for a in [.2,.25] for m in ['forecast','repair','variance','direct','target']]
 elif split=='resolution':tasks=[('shared',10200+i,.2,m,r) for i in range(30) for m in ['forecast','direct'] for r in [5,21,41]]
 elif split=='domain':tasks=[(dict(e,id=e['id']+f'_L{h}',horizon=h),10400+i,.2,m,21) for e in envs() for h in [6000,60000] for i in range(20) for m in ['repair','forecast','variance','variance_ungated','direct','target']]
 else:raise ValueError(split)
 for case,seed,target,method,res in tasks:
  env=case if isinstance(case,dict) else None;name=env['id'] if env else case;path=out/f'{name}_{seed}_{target}_{method}_{res}.json'
  if path.exists():d=json.loads(path.read_text())
  else:
   pr=CellProvider(seed,env) if env else Provider(seed,case);kw=dict(prior=env['prior'],costs=env['cost'],weights=env['weights']) if env else {};d=run(pr,method,target,L=env['horizon'] if env else (120000 if target==.2 else 60000),res=res,gate=method!='variance_ungated',**kw);d.update(seed=seed,environment=name,env=env,case=name);finish(pr,d,path,env=env,case=case if not env else 'shared')
  summary.append({k:v for k,v in d.items() if k not in ['trace','expiry_excess','env','weights','costs']});print(split,name,seed,target,method,res,d['success'],round(d['optional']),d['reason'],flush=True)
 pd.DataFrame(summary).to_csv(out/'summary.csv',index=False)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--split',required=True);a=ap.parse_args();main(a.split)
