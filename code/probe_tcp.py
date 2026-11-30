"""Focused single-host nominal physical test of the frozen probe controllers."""
import audit_design as ad
import audit_target as at
from revision_tcp import System,stats
from outage_learning import Learner
from audit_design import *
OUT=AOUT/'physical';OUT.mkdir(exist_ok=True)
class PhysicalProvider:
 system=None;baseline=None;tag=0
 def __init__(self,seed,case):
  self.seed=seed;self.case=case;self.index=0;self.records=[];self.rows=[];self.sim_seconds=0.;self.net=Learner(self.system.d,seed,False);self.extra_wall=0.
 def get(self,source,n=100):
  tick=time.perf_counter();rows=[]
  if self.baseline is not None and self.index<60:
   assert np.max(source)==0;rows=self.baseline[self.index*100:(self.index+1)*100]
  else:
   for c in range(2):
    w=worlds(n//2,[90201,self.seed,self.index,c],SETS[self.case][c]);rng=np.random.default_rng([90202,self.seed,self.index,c]);macro=(rng.random(n//2)<source[c]).astype(int)
    for j in range(n//2):
     row,_=self.system.one(self.net,w,j,CHEAP if macro[j] else REACT,rng,200000+self.tag*10000+self.index*2+c);row.update(c=c,macro=int(macro[j]),batch=self.index);rows.append(row)
   self.extra_wall+=time.perf_counter()-tick
  log=dict(c=np.array([r['c'] for r in rows]),macro=np.array([r['macro'] for r in rows]),h=np.array([r['history'] for r in rows]),action=np.array([r['action'] for r in rows]),y=np.array([r['failure'] for r in rows]),cost=np.array([r['deadline'] for r in rows]));self.records.append(log);self.rows.extend(rows);self.index+=1;self.sim_seconds+=time.perf_counter()-tick;return log
 def save(self,path):np.savez_compressed(path,**{k:np.concatenate([x[k] for x in self.records]) for k in self.records[0]})
def run(seed):
 sy=System(seed,.002,32768);PhysicalProvider.system=sy;PhysicalProvider.baseline=None;PhysicalProvider.tag=0
 try:
  path=OUT/f'baseline_{seed}.json'
  if path.exists():base=json.loads(path.read_text())
  else:
   pr=PhysicalProvider(seed,'shared')
   for _ in range(60):pr.get([0,0])
   base=dict(rows=pr.rows,wall=pr.extra_wall,initialization=sy.initialization);path.write_text(json.dumps(base));print(seed,'baseline',round(base['wall'],2),flush=True)
  PhysicalProvider.baseline=base['rows'];ad.Provider=PhysicalProvider;at.Provider=PhysicalProvider
  order=np.random.default_rng([90203,seed]).permutation(['design','direct_plausible','reactive','target_probe','target_direct_plausible']).tolist()
  for tag,method in enumerate(order):
   path=OUT/f'result_{seed}_{method}.json'
   if path.exists():continue
   PhysicalProvider.tag=tag+1
   if method.startswith('target'):
    pr,d=at.task(seed,'shared',target=.2,L=120000,method=method.removeprefix('target_'));a=np.full(2,.2) if d['success'] else np.zeros(2)
   else:pr,d=ad.execute(seed,'shared',60000,method,prior_rows=6000);a=np.array(d['policy'])
   pr.save(path.with_suffix('.npz'));pd.DataFrame(pr.rows).to_csv(OUT/f'audit_{seed}_{method}.csv',index=False);st=stats(pr.rows);net=Learner(sy.d,seed,False);w=worlds(120,[90204,seed],'shared_shocks',sticky=1 if seed%2==0 else 5);rng=np.random.default_rng([90205,seed]);train=[];tick=time.perf_counter()
   if d['admitted']:
    for j in range(120):
     pol=(1-a[j%2])*REACT+a[j%2]*CHEAP;row,G=sy.one(net,w,j,pol,rng,800000+tag);net.v-=1.6*G;row.update(round=j);train.append(row)
   wall=time.perf_counter()-tick;pd.DataFrame(train).to_csv(OUT/f'deployment_{seed}_{method}.csv',index=False);np.savez_compressed(OUT/f'model_{seed}_{method}.npz',params=net.v)
   d.update(workflow=method,physical=True,unit=.002,padding=32768,standing_wall=base['wall'],extra_wall=pr.extra_wall,acquisition_wall=base['wall']+pr.extra_wall,acquisition_bytes=st['bytes'],worker_cpu=st['worker_cpu'],acquired_rounds=len(pr.rows),training_wall=wall,training_failure=sum(x['failure'] for x in train),training_rounds=len(train),selected_alpha=a.tolist(),initialization=sy.initialization,job_seconds=sy.initialization+base['wall']+pr.extra_wall+d['cpu_seconds']+wall,scope='Nominal conditional certificates; regenerated injected audit states; single-host OS transfer unbounded',order=order)
   # Inherited Monte Carlo wait/risk fields describe the simulator, not physical risk.
   for k in ['wait','risk','total']:d.pop(k,None)
   path.write_text(json.dumps(d));print(seed,method,d['admitted'],d.get('success'),d['reason'],a,round(d['extra_wall'],2),flush=True)
 finally:sy.close();PhysicalProvider.baseline=None
if __name__=='__main__':
 for seed in range(8000,8004):run(seed)
 rows=[]
 for p in OUT.glob('result_*.json'):
  d=json.loads(p.read_text());rows.append({k:v for k,v in d.items() if k not in ['trace','records','policy','selected_alpha','order']})
 pd.DataFrame(rows).to_csv(OUT/'summary.csv',index=False)
