"""Frozen live acquisition controller. Decision logic sees observed cells only."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
import sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent));from bounds_core import v,required_counts
from pooled_fast import pooled_bound
from stream import Stream
METHODS=['variance','guard64','guard256','tuned','marginal','priced_marginal','joint','joint_tuned','priced_marginal_pure']
def run(e,method,stream):
 assert method in METHODS
 start=time.perf_counter();excluded_time=0.;C=e['C'];cost=np.array(e['costs']);w=np.array(e['weights']);a=e['target'];L=e['L'];B=e['budget'];n=np.zeros((C,2),int)
 s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));records=[];checks=[];success=False;reason='baseline_failed';plan_cpu=screen_cpu=0.
 def elapsed():return time.perf_counter()-start-excluded_time
 def acquire(dn):
  nonlocal excluded_time
  tg=time.perf_counter();dj=np.zeros_like(dn);dk=np.zeros_like(dn)
  for c,i in np.argwhere(dn>0):dj[c,i],dk[c,i]=stream.get(c,i,int(s.n[c,i]),int(dn[c,i]))
  records.append([dn.tolist(),dj.tolist(),dk.tolist()]);excluded_time+=time.perf_counter()-tg
  v.update(s,dn,dj,dk,cost)
 dn=n.copy();dn[:,0]=e['prior'];acquire(dn);base=float(s.paid);admitted=bool(s.up[:,0].max()<=.15)
 tuned=method in ['tuned','marginal','priced_marginal','joint_tuned']
 if admitted:
  for step in range(301):
   opt=float(s.paid)-base;risk=v.target_bounds(s,a);gl=a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2]);gu=a*np.sum(w*(cost[:,0]-cost[:,1])*s.up[:,2]);excluded=bool(np.any((1-a)*s.lo[:,0]+a*s.lo[:,1]>.15));cpu=elapsed()
   if risk.max()<=.15 and L*gl>=opt+cpu/.002:success=True;reason='certified';break
   if excluded:reason='target_excluded';break
   if L*gu<opt+cpu/.002:reason='economic_futility';break
   if step==300:reason='iteration_limit';break
   active=risk>.15
   if not active.any():active[:]=True
   per=min(50,int(max(0,B-opt)//np.sum(cost.max(-1)*active)))
   if per<1:reason='budget';break
   emp=(s.k+.5)/(s.n+1);ec=(1-a)*emp[:,0]+a*emp[:,1];emax=float(ec.max())
   threshold=bool(np.any((s.n.min(-1)>=24)&(ec>.20))) if tuned else bool(np.all(s.n>=int(method[5:])) and emax>.16) if method.startswith('guard') else False
   need=0.;screen=False
   if not threshold:
    t=time.perf_counter()
    if method=='marginal':need=float(required_counts(s.n,s.k,s.up[:,:2],s.lo[:,:2],a,B-opt).sum())
    elif method in ['priced_marginal','priced_marginal_pure','joint','joint_tuned']:need=pooled_bound(s,a,cost,B-opt,simple=method in ['priced_marginal','priced_marginal_pure'],segments=64)[0]
    screen_cpu+=time.perf_counter()-t;cpu=elapsed()
    screen=bool(need>B-opt+1e-8 or opt+cpu/.002+need>L*gu+1e-8)
   checks.append(dict(step=step,opt=opt,need=need,cpu=elapsed(),screen=screen,threshold=threshold,empmax=emax))
   if threshold:reason='threshold_stop';break
   if screen:reason='structural_stop';break
   count=active.astype(int)*per;t=time.perf_counter();u,_=v.choose(s,a,cost,w,count,active);n1=np.rint(count*u).astype(int);dn=np.stack([count-n1,n1],-1);plan_cpu+=time.perf_counter()-t;acquire(dn)
 opt=float(s.paid)-base;cpu=elapsed()
 # Outcome-law values below are used only for evaluation, after decisions finish.
 gain=a*np.sum(w*(cost[:,0]-cost[:,1])*np.array(e['p']));br=np.sum(w*(1+(cost[:,0]-1)*np.array(e['p'])))
 return dict(method=method,admitted=admitted,success=bool(success),reason=reason,optional=opt,cpu=cpu,plan_cpu=plan_cpu,screen_cpu=screen_cpu,base=base,additional=opt+cpu/.002,total=base+L*br+opt+cpu/.002-success*L*gain,baseline_total=base+L*br,gain=float(gain),gain_lower=float(a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2])),risk_upper=float(v.target_bounds(s,a).max()),records=records,checks=checks)
