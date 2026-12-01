"""Finite-battery routing simulation. Energy units are illustrative, not measurements."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']: os.environ[key]='1'
from pathlib import Path
import argparse, gzip, hashlib, json, time
import numpy as np
import primitives as v
from pooled_fast import pooled_bound

P=Path(__file__).resolve().parent
METHODS=['joint','guard256','priced_marginal','skip_small','immediate']
TARIFF=np.array([4.,8.,16.])
WEIGHTS=np.array([.5,.3,.2])
MAX_EPOCHS=8
TTL=4000
MISSION=16000
CPU_TARIFF=1.0  # modeled controller energy units per measured host CPU second

def serial(x):
 if isinstance(x,np.ndarray): return x.tolist()
 if isinstance(x,np.generic): return x.item()
 raise TypeError(type(x).__name__)

class Battery:
 def __init__(self,capacity,reserve):
  self.initial=np.array(capacity,float);self.energy=self.initial.copy();self.reserve=reserve*self.initial
  self.used={k:np.zeros((3,3)) for k in ['baseline','audit','deployment','telemetry','background']}
  self.blocked=0;self.bad_launch=0
 def eligible(self,path,amount=0.):
  return bool(np.all(self.energy[path]-amount*WEIGHTS>=self.reserve[path]-1e-9))
 def candidate(self):
  return next((p for p in [0,1] if self.eligible(p,TARIFF[p])),None)
 def pay(self,path,amount,kind):
  assert amount>=0
  if not self.eligible(path,amount): self.blocked+=1;return False
  self.energy[path]-=amount*WEIGHTS;self.used[kind][path]+=amount*WEIGHTS
  assert np.all(self.energy[path]>=self.reserve[path]-1e-8)
  return True
 def background(self):
  # Exogenous traffic continues even on paths retired by this service.
  drain=np.array([.08,.10,.01])[:,None]*np.ones((3,3))
  debit=np.minimum(self.energy,drain);self.energy-=debit;self.used['background']+=debit
 def telemetry(self):
  debit=np.minimum(self.energy,np.full((3,3),.01));self.energy-=debit;self.used['telemetry']+=debit
 def check(self):
  assert np.all(self.energy>=-1e-8)
  assert np.allclose(self.initial-self.energy,sum(self.used.values()),atol=1e-7)

def environment(seed,law,candidate):
 rng=np.random.default_rng(seed)
 cap=np.array([[350,500,650],[900,1100,1400],[60000,90000,110000]],float)*rng.uniform(.9,1.1,(3,3))
 p=rng.uniform([.55,.65],[.65,.75]);b=rng.uniform(.003,.008,2)
 q=rng.uniform(.015,.035,(2,2)) if law=='benign' else rng.uniform(.28,.34,(2,2))
 return dict(seed=seed,law=law,candidate=candidate,p=p,b=b,q=q,capacity=cap,reserve=[.1,.2,.35][seed%3])

class Observations:
 def __init__(self,e,epoch,battery,candidate):
  self.e=e;self.epoch=epoch;self.battery=battery;self.candidate=candidate;self.cache={};self.records=[]
 def get(self,c,i,start,n,kind):
  path=2 if i==0 else self.candidate
  assert path is not None
  if not self.battery.eligible(path,n*TARIFF[path]):return None
  key=(c,i,kind)
  if key not in self.cache:
   rng=np.random.default_rng([71713,self.e['seed'],self.epoch,c,i,0 if kind=='baseline' else 1])
   u=rng.random(40000);q=self.e['b'][c] if i==0 else self.e['q'][path,c]
   self.cache[key]=np.vstack([np.zeros(2,int),np.stack([u<self.e['p'][c],u<q],-1).cumsum(0)])
  z=self.cache[key];j,k=map(int,z[start+n]-z[start]);cost=float(n+j*(TARIFF[path]-1))
  assert self.battery.pay(path,cost,kind)
  self.records.append(dict(context=c,action=i,path=path,start=int(start),n=int(n),j=j,k=k,cost=cost,kind=kind))
  return j,k

def acquire(e,method,quota,battery,candidate,epoch,remaining,prior=200):
 """Same stopping controls; all receive identical battery launch guards."""
 start=time.process_time();C=2;a=.3;cost=np.tile([16,TARIFF[candidate] if candidate is not None else 16],(2,1));w=np.full(2,.5)
 n=np.zeros((2,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((2,3)),np.ones((2,3)),np.array(0.),np.zeros(2,int),np.zeros(2,int))
 stream=Observations(e,epoch,battery,candidate);checks=[];base=0.;success=False;admitted=False;reason='baseline_energy'
 baseline_energy=0.;optional=0.
 def take(dn,kind):
  # Guard the entire batch before any draw; neither control can overspend a relay.
  for i in range(2):
   path=2 if i==0 else candidate
   if int(dn[:,i].sum()) and (path is None or not battery.eligible(path,int(dn[:,i].sum())*TARIFF[path])):return False
  dj=np.zeros_like(dn);dk=np.zeros_like(dn)
  for c,i in np.argwhere(dn>0):
   z=stream.get(c,i,int(s.n[c,i]),int(dn[c,i]),kind);assert z is not None;dj[c,i],dk[c,i]=z
  v.update(s,dn,dj,dk,cost);return True
 dn=n.copy();dn[:,0]=prior
 if take(dn,'baseline'):
  base=float(s.paid);baseline_energy=base;admitted=bool(s.up[:,0].max()<=.15);reason='baseline_failed'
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
     if not take(dn,'audit'):reason='relay_energy';break
  optional=float(s.paid)-base
 cpu=time.process_time()-start
 if success and remaining*gl<optional+CPU_TARIFF*cpu:success=False;reason='final_cpu_gate'
 battery.check()
 return dict(method=method,quota=quota,candidate=candidate,epoch=epoch,admitted=admitted,success=success,reason=reason,baseline_energy=baseline_energy,optional_energy=optional,controller_seconds=cpu,controller_energy=CPU_TARIFF*cpu,total_acquisition=baseline_energy+optional+CPU_TARIFF*cpu,risk_upper=float(v.target_bounds(s,a).max()),counts=s.n.tolist(),failures=s.k.tolist(),checks=checks,records=stream.records)

def mission(e,method,quota):
 battery=Battery(e['capacity'],e['reserve']);audits=[];events=[];routes=np.zeros(3,int);good=failed=attempted=0;cpu=0.;epoch=0;expires=-1;target=None;admitted=False;renew=True;last_candidate=-1;reason='horizon';stale_uses=0
 rng=np.random.default_rng([82111,e['seed']]);draws=rng.random((MISSION,4));telemetry_cpu=0.
 for packet in range(MISSION):
  battery.background()
  if packet%25==0:battery.telemetry()
  candidate=battery.candidate()
  if candidate!=last_candidate:
   events.append(dict(packet=packet,event='candidate_change',previous=last_candidate,candidate=candidate,energy=battery.energy.tolist()))
   if last_candidate!=-1 and candidate is not None and method!='immediate' and not(method=='skip_small' and quota==192):renew=True
   last_candidate=candidate
  if target is not None and target!=candidate:
   events.append(dict(packet=packet,event='certificate_invalidated_energy',previous=target,candidate=candidate));target=None
   if candidate is not None and method!='immediate' and not(method=='skip_small' and quota==192):renew=True
  if packet>=expires:renew=True;target=None
  if renew:
   if epoch==MAX_EPOCHS:reason='epoch_limit';break
   epoch+=1
   r=acquire(e,method,quota,battery,candidate,epoch,min(TTL,MISSION-packet));audits.append(dict(packet=packet,**r));cpu+=r['controller_seconds'];admitted=r['admitted'];expires=packet+TTL;renew=False
   if not admitted:reason=r['reason'];break
   target=candidate if r['success'] else None
   # Audits may themselves take a preferred path below its next-launch reserve.
   if target is not None and not battery.eligible(target,TARIFF[target]):target=None
  if not battery.eligible(2,TARIFF[2]):reason='fallback_energy';break
  path=target if target is not None and draws[packet,0]<.3 else 2
  if path!=2 and not battery.eligible(path,TARIFF[path]):path=2;target=None;renew=True
  c=int(draws[packet,1]>=.5);j=int(draws[packet,2]<e['p'][c]);q=e['b'][c] if path==2 else e['q'][path,c];k=int(draws[packet,2]<q)
  assert packet<expires and admitted
  if path!=2:assert target==candidate
  assert battery.pay(path,1+j*(TARIFF[path]-1),'deployment')
  routes[path]+=1;attempted+=1;good+=1-k;failed+=k
 else:packet=MISSION
 battery.check()
 return dict(method=method,quota=quota,seed=e['seed'],law=e['law'],reserve=e['reserve'],attempted=attempted,delivered=good,failures=failed,unserved=MISSION-attempted,reason=reason,replacements=sum(x['success'] for x in audits),epochs=epoch,routes=routes.tolist(),events=events,audits=audits,initial=battery.initial.tolist(),final=battery.energy.tolist(),energy={k:float(x.sum()) for k,x in battery.used.items()},controller_seconds=cpu,controller_energy=CPU_TARIFF*cpu,stale_uses=stale_uses,energy_ledger_error=float(np.max(np.abs(battery.initial-battery.energy-sum(battery.used.values())))))

def run_block(index,pilot=False):
 seed=(912000 if pilot else 1931000)+index
 law=['benign','near_binding'][index%2];candidate=(index//2)%2;e=environment(seed,law,candidate)
 # Standardized qualification snapshots isolate stopping from endogenous battery depletion.
 snapshot=[]
 for quota in [192,6144]:
  for method in METHODS:
   b=Battery(e['capacity']*100,e['reserve']);r=acquire(e,method,quota,b,candidate,1,TTL)
   r.update(block=index,law=law,path=['low','medium'][candidate]);snapshot.append(r)
 missions=[]
 if index<24 or pilot:
  for quota in [192,6144]:
   for method in METHODS:missions.append(mission(e,method,quota))
 return dict(block=index,pilot=pilot,environment=e,snapshots=snapshot,missions=missions)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--pilot',action='store_true');ap.add_argument('--blocks',type=int,default=60);args=ap.parse_args()
 if not args.pilot:
  freeze=json.loads((P/'FREEZE.json').read_text())
  for name,h in freeze['sha256'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==h,name
 out=P/('pilot_records' if args.pilot else 'records');out.mkdir(exist_ok=True)
 for i in range(args.blocks):
  path=out/f'{i:03d}.json.gz'
  if path.exists():continue
  r=run_block(i,args.pilot);path.write_bytes(gzip.compress(json.dumps(r,default=serial,allow_nan=True).encode(),mtime=0))
  print(i,r['environment']['law'],[(x['method'],x['quota'],x['success'],x['reason'],round(x['optional_energy'])) for x in r['snapshots']],flush=True)
if __name__=='__main__':main()
