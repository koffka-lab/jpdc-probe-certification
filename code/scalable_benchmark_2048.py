"""User-requested 2048-context timing extension; original frozen campaign unchanged."""
import os
os.sched_setaffinity(0,{0})
from scalable_acquisition import *
import pandas as pd
path=OUT/'analysis/search_benchmark_2048.csv'
if path.exists():raise SystemExit('Refusing to overwrite measured timing records')
rows=[];C=2048
for block in range(30):
 rng=np.random.default_rng(31000+block);nn=rng.integers(100,3000,(C,2));jj=rng.binomial(nn,.7);kk=rng.binomial(jj,np.array([.04,.5]));s=State(nn,jj,kk,np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));bounds(s)
 e=environment(C,'heterogeneous');co=np.array(e['costs']);w=np.array(e['weights']);n=np.full(C,50);active=np.ones(C,bool)
 for kind in ['variance','deficit']:
  for direct in [False,True]:
   tick=time.perf_counter();A,B,g=source_arrays(s,.2,co,w,n,active,kind,direct);u,info=fractional_search(A,B,g);elapsed=time.perf_counter()-tick
   assert info['gap']<=1e-12
   rows.append(dict(C=C,block=block,kind=kind,direct=direct,seconds=elapsed,iterations=info['iterations'],gap=info['gap'],score_array_bytes=A.nbytes+B.nbytes+g.nbytes))
df=pd.DataFrame(rows);df.to_csv(path,index=False)
print(df.groupby(['kind','direct']).agg(median_seconds=('seconds','median'),maximum_iterations=('iterations','max'),array_bytes=('score_array_bytes','max')).to_string());print('pooled median',df.seconds.median())
