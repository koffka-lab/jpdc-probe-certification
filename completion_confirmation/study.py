"""Prospective paired confirmation of structural stopping; no learned components.
Shared seeds supply identical actual prefixes until a method stops. Each workflow
executes its own live loop and charges its measured controller computation.
"""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
import sys,time,json,gzip,hashlib
from pathlib import Path
import numpy as np
from scipy.special import gammaln
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'rl_revision'))
from prototype import v,required_counts
METHODS=['variance','structural','cold_floor','threshold']

def contract(i):
 cell=i//120;j=i%120;near=cell//3;budget_per_context=[24,96,384][cell%3];C=[32,128][j%2];seed=930000+i
 rng=np.random.default_rng(seed);p=rng.uniform(.65,.85,C);b=rng.uniform(.02,.035,C)
 q=rng.uniform(.56,.60,C) if near else rng.uniform(.18,.28,C)
 cost=np.stack([rng.uniform(3.5,4.5,C),rng.uniform(1.8,2.2,C)],-1)
 w=rng.lognormal(0,.6,C);w/=w.sum()
 return dict(seed=seed,C=C,cell=f'{"near" if near else "comfortable"}_{budget_per_context}',p=p.tolist(),b=b.tolist(),q=q.tolist(),costs=cost.tolist(),weights=w.tolist(),prior=[3000]*C,target=.2,L=float(5*budget_per_context*C),budget=float(budget_per_context*C))

def cold_floor(C):
 # Known zero baseline and no failures are deliberately optimistic for every law.
 theta=v.EPS/.2;eta=.04/(3*C);n=0
 while gammaln(n+.5)-.5*np.log(np.pi)-gammaln(n+1)-n*np.log1p(-theta)<-np.log(eta):n+=1
 return n

def run(e,method):
 C=e['C'];cost=np.array(e['costs']);w=np.array(e['weights']);a=e['target'];L=e['L'];B=e['budget'];rng=np.random.default_rng(e['seed']+1000000)
 n=np.zeros((C,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int))
 cpu=0.;records=[];checks=[];success=False;reason='baseline_failed';screen_cpu=0.;static_n=None
 def acquire(u,count):
  nonlocal cpu
  n1=rng.binomial(count,u);dn=np.stack([count-n1,n1],-1);dj=rng.binomial(dn,np.array(e['p'])[:,None]);dk=rng.binomial(dj,np.stack([e['b'],e['q']],-1)/np.array(e['p'])[:,None]);records.append([dn.tolist(),dj.tolist(),dk.tolist()])
  t=time.perf_counter();v.update(s,dn,dj,dk,cost);cpu+=time.perf_counter()-t
 acquire(np.zeros(C),np.array(e['prior']));base=float(s.paid);admitted=bool(s.up[:,0].max()<=v.EPS)
 if admitted:
  for step in range(301):
   t=time.perf_counter();opt=float(s.paid)-base;risk=v.target_bounds(s,a);gl=a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2]);gu=a*np.sum(w*(cost[:,0]-cost[:,1])*s.up[:,2]);excluded=bool(np.any((1-a)*s.lo[:,0]+a*s.lo[:,1]>v.EPS));cpu+=time.perf_counter()-t
   if risk.max()<=v.EPS and L*gl>=opt+cpu/v.UNIT:success=True;reason='certified';break
   if excluded:reason='target_excluded';break
   if L*gu<opt+cpu/v.UNIT:reason='economic_futility';break
   if step==300:reason='iteration_limit';break
   active=risk>v.EPS
   if not active.any():active[:]=True
   t=time.perf_counter();per=min(50,int(max(0,B-opt)//np.sum(cost.max(-1)*active)));cpu+=time.perf_counter()-t
   if per<1:reason='budget';break
   t=time.perf_counter();need=0;empmax=0
   if method=='structural':need=int(required_counts(s.n,s.k,s.up[:,:2],s.lo[:,:2],a,B-opt).sum())
   elif method=='cold_floor':
    if static_n is None:static_n=cold_floor(C)
    need=int(np.maximum(0,static_n-s.n[:,1]).sum())
   elif method=='threshold':
    emp=(s.k+.5)/(s.n+1);empmax=float(np.max((1-a)*emp[:,0]+a*emp[:,1]))
   elapsed=time.perf_counter()-t;cpu+=elapsed;screen_cpu+=elapsed
   stop=(method in ['structural','cold_floor'] and (need>B-opt+1e-8 or opt+cpu/v.UNIT+need>L*gu+1e-8)) or (method=='threshold' and empmax>.16)
   checks.append(dict(step=step,opt=opt,cpu=cpu,need=need,remaining=B-opt,gain_upper=float(gu),risk_upper=float(risk.max()),empmax=empmax,stop=bool(stop)))
   if stop:reason=method+'_stop';break
   count=active.astype(int)*per;t=time.perf_counter();u,_=v.choose(s,a,cost,w,count,active);cpu+=time.perf_counter()-t
   acquire(u,count)
 opt=float(s.paid)-base;gain=a*np.sum(w*(cost[:,0]-cost[:,1])*np.array(e['p']));baseline_round=np.sum(w*(1+(cost[:,0]-1)*np.array(e['p'])))
 return dict(method=method,admitted=admitted,success=bool(success),reason=reason,optional=opt,cpu=cpu,screen_cpu=screen_cpu,base=base,additional=opt+cpu/v.UNIT,total=base+L*baseline_round+opt+cpu/v.UNIT-success*L*gain,baseline_total=base+L*baseline_round,gain=float(gain),gain_lower=float(a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2])),risk_upper=float(v.target_bounds(s,a).max()),records=records,checks=checks)

def main():
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--start',type=int,default=0);ap.add_argument('--stop',type=int,default=720);ap.add_argument('--out',default='completion_confirmation/records');args=ap.parse_args();out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
 for i in range(args.start,args.stop):
  path=out/f'{i:04d}.json.gz'
  if path.exists():raise RuntimeError('Refuse to overwrite acquired record '+str(path))
  e=contract(i);order=list(np.random.default_rng(e['seed']+789).permutation(METHODS));runs={m:run(e,m) for m in order}
  d=dict(index=i,contract=e,order=order,runs=runs);path.write_bytes(gzip.compress(json.dumps(d).encode()))
  print(i,e['cell'],e['C'],{m:(z['success'],round(z['additional']),z['reason']) for m,z in runs.items()},flush=True)
if __name__=='__main__':main()
