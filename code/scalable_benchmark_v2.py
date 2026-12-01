"""Measured finite-grid search scaling, including score construction."""
import os
os.sched_setaffinity(0,{0})
from scalable_acquisition_v2 import *
from scalable_search_checks_v2 import brute
import pandas as pd

def state(C,seed):
 rng=np.random.default_rng(seed);nn=rng.integers(100,3000,(C,2));jj=rng.binomial(nn,.7);kk=rng.binomial(jj,np.array([.04,.5]));s=State(nn,jj,kk,np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));bounds(s);return s
rows=[]
for C in [2,4,8,16,32,64,128,256,512,1024,2048]:
 for block in range(30):
  s=state(C,31000+block);e=environment(C,'heterogeneous');co=np.array(e['costs']);w=np.array(e['weights']);n=np.full(C,50);active=np.ones(C,bool)
  for kind in ['variance','deficit']:
   for direct in [False,True]:
    tick=time.perf_counter();A,B,g=source_arrays(s,.2,co,w,n,active,kind,direct);u,info=fractional_search(A,B,g);elapsed=time.perf_counter()-tick
    rows.append(dict(C=C,block=block,kind=kind,direct=direct,seconds=elapsed,iterations=info['iterations'],gap=info['gap'],relative_gap=info['relative_gap'],score_array_bytes=A.nbytes+B.nbytes+g.nbytes))
pd.DataFrame(rows).to_csv(OUT/'analysis_v2/search_benchmark.csv',index=False)
br=[]
for C in [2,3,4]:
 for block in range(30):
  s=state(C,32000+block);e=environment(C,'favorable');tick=time.perf_counter();A,B,g=source_arrays(s,.2,np.array(e['costs']),np.array(e['weights']),np.full(C,50),np.ones(C,bool));u,info=fractional_search(A,B,g);dt=time.perf_counter()-tick
  tick=time.perf_counter();v,val=brute(A,B,g);bt=time.perf_counter()-tick;ix=np.abs(g-u[:,None]).argmin(1);assert abs(A[np.arange(C),ix].sum()/B[np.arange(C),ix].sum()-val)<1e-10
  br.append(dict(C=C,block=block,scalable_seconds=dt,exhaustive_seconds=bt,combinations=21**C))
pd.DataFrame(br).to_csv(OUT/'analysis_v2/exhaustive_benchmark.csv',index=False)
print(pd.DataFrame(rows).groupby('C').agg(seconds=('seconds','median'),maximum_iterations=('iterations','max'),array_bytes=('score_array_bytes','max')).to_string())
