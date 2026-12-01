"""Frozen full-acquisition extension; unchanged controller, new independent blocks."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
import multiprocessing as mp,json,hashlib,gzip
import numpy as np
from scalable_acquisition_v2 import run,environment,OUT,ROOT
METHODS=['reactive','probe_variance','direct_variance','target','mdp_probe','mdp_direct']
def worker(core,q):
 os.sched_setaffinity(0,{core})
 while True:
  task=q.get()
  if task is None:return
  C,e,L,seed=task
  methods=np.random.default_rng([92001,seed,C,L]).permutation(METHODS)
  for method in methods:
   path=OUT/'confirmation_v2'/f'{e}_C{C}_L{L}_{seed}_{method}.json.gz'
   if path.exists():raise RuntimeError('Refusing overwrite: '+str(path))
   d=run(seed,environment(C,e),str(method),L);d['affinity']=[core];d['method_order']=methods.tolist()
   # Cumulative arrays are exactly reconstructible from retained batch records.
   for row in d['trace']:
    for key in ['n','j','k','lo','up','fn','fk']:row.pop(key,None)
   d['trace_storage']='Cumulative states reconstructed from batch records; online scalar gates and MDP values retained.'
   with gzip.open(path,'wt',compresslevel=5) as f:json.dump(d,f)
  print(json.dumps(dict(C=C,environment=e,L=L,seed=seed,status='complete')),flush=True)
def main():
 for filename in ['SCALING_V2_FREEZE.json']:
  freeze=json.loads((ROOT/filename).read_text())
  for n,h in freeze['sha256'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
 dest=OUT/'confirmation_v2';dest.mkdir(exist_ok=True);assert not list(dest.glob('*.json.gz')),'Confirmation directory must be empty'
 tasks=[(C,e,L,seed) for seed in range(23000,23020) for C in [2,8,32,128,256,512,1024,2048] for e in ['favorable','heterogeneous','infeasible'] for L in [6000,120000,960000]]
 tasks += [(C,e,15360000,seed) for seed in range(23000,23080) for C in [2,8,32,128,256,512,1024,2048] for e in ['favorable','heterogeneous','infeasible'] if e=='favorable' or seed<23020]
 assert len(tasks)*6==14400
 np.random.default_rng(99129).shuffle(tasks);q=mp.Queue()
 for task in tasks:q.put(task)
 procs=[mp.Process(target=worker,args=(core,q)) for core in range(2,9)]
 for p in procs:p.start()
 for p in procs:q.put(None)
 for p in procs:p.join();assert p.exitcode==0,p.exitcode
 assert len(list(dest.glob('*.json.gz')))==14400
 print('14400 corrected workflows completed',flush=True)
if __name__=='__main__':main()
