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
METHODS=['variance','structural','threshold','threshold_warm16','threshold_warm64']

def contract(i):
 cell=i//120;j=i%120;kind=['control','baseline_shift','mixture_shift','adverse_shift'][cell//2];quota=[192,1536][cell%2];C=[32,128][j%2];seed=1430000+i
 rng=np.random.default_rng(seed);p=rng.uniform(.65,.85,C);b=rng.uniform(.085,.095,C) if kind=='baseline_shift' else rng.uniform(.02,.035,C)
 ranges={'control':(.18,.28),'baseline_shift':(.10,.20),'mixture_shift':(.16,.24),'adverse_shift':(.45,.55)};q=rng.uniform(*ranges[kind],C);a=.4 if kind in ['mixture_shift','adverse_shift'] else .2
 tariff=[4.,8.][(j//2)%2];cost=np.stack([rng.uniform(.9*tariff,1.1*tariff,C),rng.uniform(1.8,2.2,C)],-1)
 w=rng.lognormal(0,.6,C);w/=w.sum();prior=[3000,6000][(j//4)%2]
 return dict(seed=seed,C=C,cell=f'{kind}_{quota}',kind=kind,quota=quota,tariff=tariff,p=p.tolist(),b=b.tolist(),q=q.tolist(),costs=cost.tolist(),weights=w.tolist(),prior=[prior]*C,target=a,L=float(10*quota*C),budget=float(quota*C))

def run(e,method):
 C=e['C'];cost=np.array(e['costs']);w=np.array(e['weights']);a=e['target'];L=e['L'];B=e['budget'];rng=np.random.default_rng(e['seed']+1000000)
 n=np.zeros((C,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int))
 cpu=0.;records=[];checks=[];success=False;reason='baseline_failed';screen_cpu=0.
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
   elif method.startswith('threshold'):
    emp=(s.k+.5)/(s.n+1);empmax=float(np.max((1-a)*emp[:,0]+a*emp[:,1]))
   elapsed=time.perf_counter()-t;cpu+=elapsed;screen_cpu+=elapsed
   warm={'threshold':0,'threshold_warm16':16,'threshold_warm64':64}.get(method,0)
   stop=(method=='structural' and (need>B-opt+1e-8 or opt+cpu/v.UNIT+need>L*gu+1e-8)) or (method.startswith('threshold') and np.all(s.n>=warm) and empmax>.16)
   checks.append(dict(step=step,opt=opt,cpu=cpu,need=need,remaining=B-opt,gain_upper=float(gu),risk_upper=float(risk.max()),empmax=empmax,stop=bool(stop)))
   if stop:reason=method+'_stop';break
   count=active.astype(int)*per;t=time.perf_counter();u,_=v.choose(s,a,cost,w,count,active);cpu+=time.perf_counter()-t
   acquire(u,count)
 opt=float(s.paid)-base;gain=a*np.sum(w*(cost[:,0]-cost[:,1])*np.array(e['p']));baseline_round=np.sum(w*(1+(cost[:,0]-1)*np.array(e['p'])))
 return dict(method=method,admitted=admitted,success=bool(success),reason=reason,optional=opt,cpu=cpu,screen_cpu=screen_cpu,base=base,additional=opt+cpu/v.UNIT,total=base+L*baseline_round+opt+cpu/v.UNIT-success*L*gain,baseline_total=base+L*baseline_round,gain=float(gain),gain_lower=float(a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2])),risk_upper=float(v.target_bounds(s,a).max()),records=records,checks=checks)

def main():
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--start',type=int,default=0);ap.add_argument('--stop',type=int,default=960);ap.add_argument('--out',default='threshold_shift/records');args=ap.parse_args();out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
 for i in range(args.start,args.stop):
  path=out/f'{i:04d}.json.gz'
  if path.exists():raise RuntimeError('Refuse to overwrite acquired record '+str(path))
  e=contract(i);order=list(np.random.default_rng(e['seed']+789).permutation(METHODS));runs={m:run(e,m) for m in order}
  d=dict(index=i,contract=e,order=order,runs=runs);path.write_bytes(gzip.compress(json.dumps(d).encode()))
  print(i,e['cell'],e['C'],{m:(z['success'],round(z['additional']),z['reason']) for m,z in runs.items()},flush=True)
if __name__=='__main__':main()
