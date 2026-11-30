"""Frozen controller in the existing cancellable nine-worker TCP environment.
Measured timing is nominal evidence, not independent physical risk certification.
"""
from prospective import *
from revision_tcp import System,stats
from outage_learning import Learner
OUT=P/'tcp';OUT.mkdir(exist_ok=True)

class PhysicalProvider(SimProvider):
 def __init__(self,system,seed,tag):
  super().__init__(seed,'shared_shocks',tag);self.system=system;self.net=Learner(system.d,seed,False);self.rows=[];self.physical=True
 def acquire(self,rho,n,kind,phase):
  tick=time.perf_counter();idx=self.count.get((kind,phase),0);self.count[kind,phase]=idx+1;tag=0 if kind in [0,1] else self.tag
  key=np.random.SeedSequence([89301,self.seed,tag,kind,phase,idx]);w=worlds(n,key,'shared_shocks');rng=np.random.default_rng([89302,self.seed,tag,kind,phase,idx]);records=[]
  for t in range(n):
   row,_=self.system.one(self.net,w,t,rho,rng,kind*100000+phase*100+idx);row.update(kind=kind,phase=phase,batch=idx,round=t);records.append(row)
  self.rows.extend(records)
  l=dict(h=np.array([r['history'] for r in records]),action=np.array([r['action'] for r in records]),failure=np.array([r['failure'] for r in records]),counts=np.array([r['counts'] for r in records]),deadline=np.array([r['deadline'] for r in records]),reserves=np.array([r['reserves'] for r in records]),messages=np.array([r['invited']+r['received'] for r in records]))
  self.records.append(dict(kind=kind,phase=phase,**l));self.sim_seconds+=time.perf_counter()-tick;return l

def case(seed):
 sy=System(seed,.002,32768);methods=['reactive','adaptive','direct_seq'];order=np.random.default_rng([89303,seed]).permutation(methods).tolist()
 try:
  for method in order:
   path=OUT/f'{seed}_{method}.json'
   if path.exists():continue
   provider=PhysicalProvider(sy,seed,METHODS.index(method)+1);d=run(provider,method,60000);provider.save(path.with_suffix('.npz'));pd.DataFrame(provider.rows).to_csv(OUT/f'audit_{seed}_{method}.csv',index=False);acq=stats(provider.rows);d.update(seed=seed,regime='physical_shared',initialization_seconds=sy.initialization,acquisition_wall=provider.sim_seconds,worker_cpu=acq['worker_cpu'],bytes=acq['bytes'],canceled=acq['canceled'],raw_rounds=len(provider.rows),order=order)
   net=Learner(sy.d,seed,False);tr=[];tick=time.perf_counter();sticky=1 if seed%2==0 else 5
   if d['admitted']:
    w=worlds(120,[89304,seed],'shared_shocks',sticky=sticky);rng=np.random.default_rng([89305,seed])
    for t in range(120):
     row,G=sy.one(net,w,t,np.array(d['policy']),rng,900000);net.v-=1.6*G;row.update(round=t);tr.append(row)
   d.update(training_wall=time.perf_counter()-tick,sticky=sticky,training_rounds=len(tr),training_failures=sum(r['failure'] for r in tr));d['job_seconds']=sy.initialization+provider.sim_seconds+d['cpu_seconds']+d['training_wall'];pd.DataFrame(tr).to_csv(OUT/f'deployment_{seed}_{method}.csv',index=False);np.savez_compressed(OUT/f'model_{seed}_{method}.npz',params=net.v);path.write_text(json.dumps(d));print('physical',seed,method,d['admitted'],d['reason'],d['planning_n'],round(d['job_seconds'],3),flush=True)
 finally:sy.close()

def collect():
 rows=[]
 for path in OUT.glob('4*.json'):
  d=json.loads(path.read_text());rows.append({k:v for k,v in d.items() if k not in ['policy','chosen','designs','trace','order']})
 pd.DataFrame(rows).to_csv(OUT/'summary.csv',index=False)

if __name__=='__main__':
 for seed in range(4000,4004):case(seed)
 collect()
