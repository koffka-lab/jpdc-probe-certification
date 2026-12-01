"""Live screened continuation controller; consumes no future trajectory.
Diagnostic simulator generator is separate from the observed-state stopping rule.
"""
import time
import numpy as np
from prototype import v, required_counts, features

def run_live(seed,e,L,model,margin=.02,maxsteps=300):
 C=len(e['p']);cost=np.array(e['costs']);w=np.array(e['weights']);a=e['target'];rng=np.random.default_rng(seed);n=np.zeros((C,2),int)
 s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));records=[];states=[];screentime=0;cpu=0
 def acquire(u,count):
  nonlocal cpu
  n1=rng.binomial(count,u);dn=np.stack([count-n1,n1],-1);dj=rng.binomial(dn,np.array(e['p'])[:,None]);dk=rng.binomial(dj,np.stack([e['b'],e['q']],-1)/np.array(e['p'])[:,None]);records.append((dn,dj,dk))
  t=time.perf_counter();v.update(s,dn,dj,dk,cost);cpu+=time.perf_counter()-t
 acquire(np.zeros(C),np.array(e['prior']))
 base=float(s.paid);admitted=s.up[:,0].max()<=v.EPS;reason='baseline_failed';success=False
 gain=a*np.sum(w*(cost[:,0]-cost[:,1])*np.array(e['p']));base_round=np.sum(w*(1+(cost[:,0]-1)*np.array(e['p'])))
 if admitted:
  for step in range(maxsteps+1):
   t=time.perf_counter();opt=float(s.paid)-base;risk=v.target_bounds(s,a);gl=a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2]);gu=a*np.sum(w*(cost[:,0]-cost[:,1])*s.up[:,2]);cpu+=time.perf_counter()-t
   if risk.max()<=v.EPS and L*gl>=opt+cpu/v.UNIT:success=True;reason='certified';break
   if np.any((1-a)*s.lo[:,0]+a*s.lo[:,1]>v.EPS):reason='excluded';break
   if L*gu<opt+cpu/v.UNIT:reason='futility';break
   if step==maxsteps:reason='iteration';break
   active=risk>v.EPS
   if not active.any():active[:]=True
   per=min(50,int(max(0,.2*L-opt)//np.sum(cost.max(-1)*active)))
   if per<1:reason='budget';break
   t=time.perf_counter();req=required_counts(s.n,s.k,s.up[:,:2],s.lo[:,:2],a,.2*L-opt);need=int(req.sum());screen_elapsed=time.perf_counter()-t;screentime+=screen_elapsed;cpu+=screen_elapsed
   screen=(need>.2*L-opt+1e-8) or (opt+cpu/v.UNIT+need>L*gu+1e-8)
   t=time.perf_counter();x=features(s,e,L,opt,cpu,step,need);ft=time.perf_counter()-t
   states.append(dict(x=x.tolist(),opt=opt,cpu=cpu,screen=bool(screen),screen_cpu=screentime,feature_seconds=ft))
   tick=time.perf_counter();stop_now=screen or model.predict(x[None])[0]<margin;cpu+=time.perf_counter()-tick+ft
   if stop_now:reason='completion_screen' if screen else 'learned_stop';break
   count=active.astype(int)*per;t=time.perf_counter();u,_=v.choose(s,a,cost,w,count,active);cpu+=time.perf_counter()-t
   acquire(u,count)
 opt=float(s.paid)-base
 return dict(seed=seed,e=e,L=L,C=C,base=base,base_round=base_round,gain=gain,admitted=bool(admitted),success=bool(success),reason=reason,opt=opt,cpu=cpu,states=states,records=[tuple(x.tolist() for x in row) for row in records],screen_cpu=screentime,gain_lower=float(a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2])))
