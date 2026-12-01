"""Unchanged protected acquisition controls adapted to accounting ledger."""
import time
import numpy as np
import primitives as v
from pooled_fast import pooled_bound
from network import TARIFF,CPU_TARIFF,Observations

def acquire(e,method,quota,ledger,candidate,epoch,remaining,prior=200):
 """Same stopping controls; all receive identical ledger launch guards."""
 start=time.process_time();C=2;a=.3;cost=np.tile([16,TARIFF[candidate] if candidate is not None else 16],(2,1));w=np.full(2,.5)
 n=np.zeros((2,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((2,3)),np.ones((2,3)),np.array(0.),np.zeros(2,int),np.zeros(2,int))
 stream=Observations(e,epoch,ledger,candidate);checks=[];base=0.;success=False;admitted=False;reason='baseline_cost'
 baseline_cost=0.;optional=0.
 def take(dn,kind):
  # Guard the entire batch before any draw; neither control can overspend a relay.
  for i in range(2):
   path=2 if i==0 else candidate
   if int(dn[:,i].sum()) and (path is None or not ledger.eligible(path,int(dn[:,i].sum())*TARIFF[path])):return False
  dj=np.zeros_like(dn);dk=np.zeros_like(dn)
  for c,i in np.argwhere(dn>0):
   z=stream.get(c,i,int(s.n[c,i]),int(dn[c,i]),kind);assert z is not None;dj[c,i],dk[c,i]=z
  v.update(s,dn,dj,dk,cost);return True
 dn=n.copy();dn[:,0]=prior
 if take(dn,'baseline'):
  base=float(s.paid);baseline_cost=base;admitted=bool(s.up[:,0].max()<=.15);reason='baseline_failed'
  if admitted:
   if method=='immediate' or candidate is None:reason='reactive'
   elif method=='skip_small' and quota==192:reason='blanket_skip'
   else:
    rule='joint' if method=='skip_small' else method
    for step in range(301):
     optional=float(s.paid)-base;cpu=time.process_time()-start
     risk=v.target_bounds(s,a);gl=a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2]);gu=a*np.sum(w*(cost[:,0]-cost[:,1])*s.up[:,2])
     if risk.max()<=.15 and remaining*gl>=optional+CPU_TARIFF*cpu:success=True;reason='certified';break
     if np.any((1-a)*s.lo[:,0]+a*s.lo[:,1]>.15):reason='target_excluded';break
     if remaining*gu<optional+CPU_TARIFF*cpu:reason='economic_futility';break
     if step==300:reason='iteration_limit';break
     active=risk>.15
     if not active.any():active[:]=True
     per=min(50,int(max(0,2*quota-optional)//np.sum(cost.max(-1)*active)))
     if per<1:reason='budget';break
     empirical=(s.k+.5)/(s.n+1);threshold=rule=='guard256' and np.all(s.n>=256) and np.max((1-a)*empirical[:,0]+a*empirical[:,1])>.16
     if threshold:reason='threshold_stop';break
     need=0.
     if rule in ['joint','priced_marginal']:
      need=pooled_bound(s,a,cost,2*quota-optional,simple=rule=='priced_marginal')[0]
      if need>2*quota-optional+1e-8 or optional+CPU_TARIFF*(time.process_time()-start)+need>remaining*gu+1e-8:
       checks.append(dict(step=step,need=need,remaining_budget=2*quota-optional));reason='structural_stop';break
     count=active.astype(int)*per;u,_=v.choose(s,a,cost,w,count,active);n1=np.rint(count*u).astype(int);dn=np.stack([count-n1,n1],-1)
     if not take(dn,'audit'):reason='relay_cost';break
  optional=float(s.paid)-base
 cpu=time.process_time()-start
 if success and remaining*gl<optional+CPU_TARIFF*cpu:success=False;reason='final_cpu_gate'
 ledger.check()
 return dict(method=method,quota=quota,candidate=candidate,epoch=epoch,admitted=admitted,success=success,reason=reason,baseline_cost=baseline_cost,optional_cost=optional,controller_seconds=cpu,controller_cost=CPU_TARIFF*cpu,total_acquisition=baseline_cost+optional+CPU_TARIFF*cpu,risk_upper=float(v.target_bounds(s,a).max()),counts=s.n.tolist(),failures=s.k.tolist(),checks=checks,records=stream.records)
