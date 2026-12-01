"""Synthetic availability/DoS model; no packets or attacks leave this process."""
import numpy as np
TARIFF=np.array([4.,8.,16.])
LANES=[1,2,3]
CPU_TARIFF=1.
HORIZON=8000
TTL=1000

def environment(seed,law,candidate):
 rng=np.random.default_rng(seed)
 p=rng.uniform([.55,.65],[.65,.75])
 d=np.array([[.018,.024],[.035,.045],[.012,.018]])*rng.uniform(.9,1.1,(3,2))
 outage=np.array([[.005,.008],[.003,.005],[.001,.002]])
 if law=='congested':d[:2]=np.array([[.23,.27],[.33,.37]])*rng.uniform(.95,1.05,(2,2))
 if law=='unreachable':outage[candidate]=[.88,.94]
 return dict(seed=seed,law=law,candidate=candidate,p=p,d=d,outage=outage)

def true_risk(e,path):
 d=np.array(e['d'])[path];o=np.array(e['outage'])[path]
 return np.array(e['p'])*(o+(1-o)*(1-(1-d)**3)**LANES[path])

class Ledger:
 def __init__(self):self.used={'baseline':np.zeros(3),'audit':np.zeros(3)}
 def eligible(self,path,amount=0.):return path is not None and amount>=0
 def pay(self,path,amount,kind):self.used[kind][path]+=amount;return True
 def check(self):assert all(np.all(x>=0) for x in self.used.values())

def episodes(e,epoch,context,path,kind,count=40000):
 """Independent reset episodes: overload 12, queue capacity 16, service 4.
 A congested relay needs >=3 slots, exceeding the 2-slot continuation deadline.
 Independent redundant lanes succeed if at least one three-relay lane is clear.
 """
 rng=np.random.default_rng([43117,e['seed'],epoch,context,path,0 if kind=='baseline' else 1])
 j=rng.random(count)<e['p'][context]
 down=rng.random(count)<e['outage'][path][context]
 node=rng.random((count,LANES[path],3))<e['d'][path][context]
 all_lanes_failed=node.any(axis=2).all(axis=1)
 k=j&(down|all_lanes_failed)
 return j,k,j&down,j&(~down)&all_lanes_failed

class Observations:
 def __init__(self,e,epoch,ledger,candidate):self.e=e;self.epoch=epoch;self.ledger=ledger;self.candidate=candidate;self.cache={};self.records=[]
 def get(self,c,i,start,n,kind):
  path=2 if i==0 else self.candidate;key=(c,path,kind)
  if key not in self.cache:
   raw=episodes(self.e,self.epoch,c,path,kind)
   self.cache[key]=np.vstack([np.zeros(4,int),np.stack(raw,-1).cumsum(0)])
  assert start+n<len(self.cache[key])
  j,k,down,congestion=map(int,self.cache[key][start+n]-self.cache[key][start])
  cost=float(n+j*(TARIFF[path]-1));self.ledger.pay(path,cost,kind)
  self.records.append(dict(context=c,action=i,path=path,start=int(start),n=int(n),j=j,k=k,unreachable=down,congestion=congestion,cost=cost,kind=kind))
  return j,k

def phase_environment(e,phase):
 """Declared security configuration changes, known to every controller."""
 x={k:(np.array(v).copy() if k in ['p','d','outage'] else v) for k,v in e.items()}
 # Common mission stages, independent of the snapshot law label.
 x['outage']=np.array([[.005,.008],[.003,.005],[.001,.002]])
 x['d']=np.array([[.018,.024],[.035,.045],[.012,.018]])
 if phase==1:x['outage'][0]=1.;x['d'][1]=[.33,.37]
 if phase==2:x['outage'][1]=1.;x['d'][0]=[.23,.27]
 return x

class Network:
 """Persistent per-relay DoS state and finite queues, unlike reset audits."""
 def __init__(self,e):
  self.e=e;self.queue=np.zeros((3,3,3));self.attack=np.zeros((3,3,3),bool)
  self.rng=np.random.default_rng([57713,e['seed']]);self.raw=self.rng.random((HORIZON,3,3,3,2))
  self.out=self.rng.random((HORIZON,3));self.bg=self.rng.random((HORIZON,3,3,3))
  self.attack_load=0.;self.overflow_load=0.;self.maxqueue=0.;self.queue_sum=0.;self.hard_down=np.zeros(3,bool)
 def tick(self,t,c,pe):
  # Attack stationary occupancy d, geometric mean run eight slots.
  d=np.array(pe['d'])[:,c,None,None];off=.125;on=np.minimum(1,d*off/(1-d))
  self.attack=np.where(self.attack,self.raw[t,:,:,:,0]>=off,self.raw[t,:,:,:,0]<on)
  self.queue=np.maximum(0,self.queue-4)
  arrivals=self.attack*6+(self.bg[t]<.2)
  for path,L in enumerate(LANES):arrivals[path,L:]=0;self.attack[path,L:]=False
  self.attack_load+=float((self.attack*6).sum());self.overflow_load+=float(np.maximum(0,self.queue+arrivals-16).sum())
  self.queue=np.minimum(16,self.queue+arrivals);self.maxqueue=max(self.maxqueue,float(self.queue.max()));self.queue_sum+=float(self.queue.sum())
  self.hard_down=self.out[t]<np.array(pe['outage'])[:,c]
 def send(self,path,j):
  if not j:return True,'initial',0.
  if self.hard_down[path]:return False,'unreachable',0.
  L=LANES[path];q=self.queue[path,:L];drop=(q+1>16).any(axis=1);deadline=(q+1>8).any(axis=1)
  ok=~(drop|deadline);delay=float(np.min(np.max((q+1)/4,axis=1)))
  self.queue[path,:L]=np.minimum(16,q+1)
  return bool(ok.any()),'delivered' if ok.any() else ('overflow' if drop.all() else 'deadline'),delay
