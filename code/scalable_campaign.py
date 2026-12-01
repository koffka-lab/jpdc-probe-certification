"""Frozen confirmation driver; one process per pinned core; never overwrite evidence."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
import multiprocessing as mp,json,hashlib,traceback
import numpy as np
from scalable_acquisition import run,environment,OUT,ROOT
METHODS=['reactive','probe_variance','direct_variance','target','mdp_probe','mdp_direct']
def worker(core,q):
 os.sched_setaffinity(0,{core})
 while True:
  task=q.get()
  if task is None:return
  C,e,L,seed=task
  methods=np.random.default_rng([92001,seed,C,L]).permutation(METHODS)
  for method in methods:
   path=OUT/'confirmation'/f'{e}_C{C}_L{L}_{seed}_{method}.json'
   if path.exists():raise RuntimeError('Refusing overwrite: '+str(path))
   d=run(seed,environment(C,e),str(method),L);d['affinity']=[core];d['method_order']=methods.tolist();path.write_text(json.dumps(d))
  print(json.dumps(dict(C=C,environment=e,L=L,seed=seed,status='complete')),flush=True)
def main():
 freeze=json.loads((ROOT/'SCALING_FREEZE.json').read_text())
 for n,h in freeze['sha256'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
 dest=OUT/'confirmation';dest.mkdir(exist_ok=True);assert not list(dest.glob('*.json')),'Confirmation directory must be empty'
 q=mp.Queue();tasks=[(C,e,L,seed) for seed in range(21000,21060) for C in [2,8,32,128] for e in ['favorable','heterogeneous','infeasible'] for L in [6000,120000,960000] if (e=='favorable' and L==960000) or seed<21020]
 np.random.default_rng(99127).shuffle(tasks)
 for t in tasks:q.put(t)
 procs=[mp.Process(target=worker,args=(core,q)) for core in range(2,9)]
 for p in procs:p.start()
 for p in procs:q.put(None)
 for p in procs:p.join();assert p.exitcode==0,p.exitcode
 assert len(list(dest.glob('*.json')))==5280
 print('5280 workflows completed',flush=True)
if __name__=='__main__':main()
