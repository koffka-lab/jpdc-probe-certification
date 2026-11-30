"""Single-host controlled CPU contention, nominal target acquisition and break-even.
Twelve randomized blocks cross idle and 50%-duty competing CPU work. No WAN claim.
"""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import time,multiprocessing as mp,hashlib,json,argparse
import numpy as np,pandas as pd
from pathlib import Path
import acquisition_v2 as v2
from audit_design import worlds,SETS,CHEAP,REACT
from revision_tcp import System,stats
from outage_learning import Learner
OUT=v2.OUT/'contention';OUT.mkdir(exist_ok=True)

def burn(stop,core):
 os.sched_setaffinity(0,{core});x=.5
 while not stop.is_set():
  tick=time.perf_counter()
  while time.perf_counter()-tick<.005:x=(x*1.0000001+.0000001)%1
  stop.wait(.005)

class Physical:
 def __init__(self,seed,system,baseline=None,tag=0):self.seed=seed;self.system=system;self.baseline=baseline;self.tag=tag;self.index=0;self.records=[];self.rows=[];self.sim_seconds=0.;self.extra_wall=0.;self.net=Learner(system.d,seed,False)
 def get(self,source,n=100):
  tick=time.perf_counter();rows=[]
  if self.baseline is not None and self.index<60:
   assert not max(source);rows=self.baseline[100*self.index:100*(self.index+1)]
  else:
   for c in range(2):
    w=worlds(n//2,[93901,self.seed,self.index,c],SETS['shared'][c]);rng=np.random.default_rng([93902,self.seed,self.index,c]);macro=(rng.random(n//2)<source[c]).astype(int)
    for j in range(n//2):
     r,_=self.system.one(self.net,w,j,CHEAP if macro[j] else REACT,rng,100000+self.index*2+c);r.update(c=c,macro=int(macro[j]),batch=self.index);rows.append(r)
   self.extra_wall+=time.perf_counter()-tick
  z=dict(c=np.array([r['c'] for r in rows]),macro=np.array([r['macro'] for r in rows]),h=np.array([r['history'] for r in rows]),y=np.array([r['failure'] for r in rows]),cost=np.array([r['deadline'] for r in rows]));self.records.append(z);self.rows.extend(rows);self.index+=1;self.sim_seconds+=time.perf_counter()-tick;return z
 def save(self,path):np.savez_compressed(path,**{k:np.concatenate([x[k] for x in self.records]) for k in self.records[0]})

def config_key(condition,cores):
 cfg=dict(workers=9,unit=.002,padding=32768,transport='loopback-default',affinity=cores,contention=condition,duty=.5 if condition=='busy' else 0.,period=.010,outage='shared_shocks',audit_model='fixed-HAR',deployment_model='updated-HAR',baseline_episodes=6000)
 return cfg,hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest()

def run(seed,condition,cores):
 path=OUT/f'{seed}_{condition}.json'
 if path.exists():return
 stop=mp.Event();load=None
 if condition=='busy':load=mp.Process(target=burn,args=(stop,cores[0]));load.start()
 sy=None
 try:
  sy=System(seed,.002,32768);cfg,key=config_key(condition,cores);bp=OUT/f'baseline_{seed}_{condition}.json'
  if bp.exists():base=json.loads(bp.read_text());assert base['configuration_key']==key
  else:
   p=Physical(seed,sy)
   for _ in range(60):p.get([0,0])
   base=dict(rows=p.rows,wall=p.extra_wall,initialization=sy.initialization,configuration_key=key);bp.write_text(json.dumps(base))
  print(seed,condition,'baseline',round(base['wall'],2),flush=True)
  results=[];order=np.random.default_rng([93903,seed,condition=='busy']).permutation(['repair','variance','direct']).tolist()
  for tag,m in enumerate(order):
   dest=OUT/f'audit_{seed}_{condition}_{m}.json'
   if dest.exists():d=json.loads(dest.read_text())
   else:
    p=Physical(seed,sy,base['rows'],tag);d=v2.run(p,m,target=.15,L=60000,res=21);p.save(dest.with_suffix('.npz'));pd.DataFrame(p.rows).to_csv(dest.with_suffix('.csv'),index=False);s=stats(p.rows);d.update(seed=seed,condition=condition,configuration_key=key,standing_wall=base['wall'],extra_wall=p.extra_wall,acquisition_wall=base['wall']+p.extra_wall,bytes=s['bytes'],worker_cpu=s['worker_cpu']);dest.write_text(json.dumps(d))
   results.append(d);print(seed,condition,m,d['admitted'],d['success'],round(d['extra_wall'],2),flush=True)
  # Both configurations collect fresh evidence. Paired deployment follows acquisition.
  deployments={};dorder=np.random.default_rng([93904,seed,condition=='busy']).permutation(['reactive','target']).tolist()
  for m in dorder:
   dest=OUT/f'deploy_{seed}_{condition}_{m}.csv'
   if dest.exists():z=pd.read_csv(dest)
   else:
    net=Learner(sy.d,seed,False);w=worlds(600,[93905,seed],'shared_shocks');rng=np.random.default_rng([93906,seed]);pol=REACT if m=='reactive' else .85*REACT+.15*CHEAP;rows=[];tick=time.perf_counter()
    for j in range(600):
     row,G=sy.one(net,w,j,pol,rng,900000);net.v-=1.6*G;row.update(round=j);rows.append(row)
    wall=time.perf_counter()-tick;z=pd.DataFrame(rows);z['loop_wall_total']=wall;z.to_csv(dest,index=False)
   deployments[m]=dict(mean_seconds=float(z.total_seconds.mean()),loop_wall=float(z.loop_wall_total.iloc[0]),failures=int(z.failure.sum()),n=len(z),p99=float(z.total_seconds.quantile(.99)),reset_mean=float(z.reset_seconds.mean()))
  result=dict(seed=seed,condition=condition,config=cfg,configuration_key=key,order=order,deployment_order=dorder,methods=[{k:v for k,v in d.items() if k!='trace'} for d in results],deployments=deployments,initialization=sy.initialization,nominal_only=True)
  path.write_text(json.dumps(result));print(seed,condition,'complete',deployments,flush=True)
 finally:
  if sy:sy.close()
  if load:stop.set();load.join(10);assert not load.is_alive()

def main(smoke=False):
 available=sorted(os.sched_getaffinity(0));cores=available[:2];os.sched_setaffinity(0,set(cores))
 if smoke:
  sy=System(9600,.002,32768)
  try:p=Physical(9600,sy);p.get([0,0]);print('SMOKE',len(p.rows),p.extra_wall,cores)
  finally:sy.close()
  return
 for seed in range(11000,11012):
  for condition in np.random.default_rng([93907,seed]).permutation(['idle','busy']):run(seed,str(condition),cores)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--smoke',action='store_true');a=p.parse_args();main(a.smoke)
