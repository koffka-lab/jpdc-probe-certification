import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import gzip,json,time
from pathlib import Path
import numpy as np
from bounds_core import v,upper
from pooled import pooled_bound as old
from pooled_fast import pooled_bound as fast,unique_upper
P=Path(__file__).resolve().parent;checks=0;seconds_old=seconds_fast=0.;maxerror=0.
for index in [0,160,240,320,400,480]:
 z=json.load(gzip.open(P/'records_1024'/f'{index:04d}.json.gz'));e=z['contract'];C=e['C'];cost=np.array(e['costs']);a=e['target'];B=e['budget'];n=np.zeros((C,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));recs=z['runs']['variance']['records'];base=0.
 for step,rec in enumerate(recs):
  v.update(s,*[np.array(x,int) for x in rec],cost)
  if step==0:base=float(s.paid)
  if step not in {0,len(recs)//2,len(recs)-1}:continue
  R=B-(float(s.paid)-base)
  t=time.perf_counter();x=old(s,a,cost,R);seconds_old+=time.perf_counter()-t
  t=time.perf_counter();y=fast(s,a,cost,R);seconds_fast+=time.perf_counter()-t
  err=abs(x[0]-y[0]);maxerror=max(maxerror,err);assert err==0
  assert np.array_equal(x[1]['priced'],y[1]['priced']);checks+=1
rng=np.random.default_rng(78243)
for i in range(20):
 n=rng.integers(1,10000,(16,32));k=rng.integers(0,10,(16,1));n=np.maximum(n,k);eta=10**(-rng.uniform(3,8));x=upper(n,k,eta);y=unique_upper(n,k,eta);assert np.array_equal(x,y);checks+=1
result=dict(status='PASS',checks=checks,max_absolute_bound_error=maxerror,old_seconds=seconds_old,deduplicated_seconds=seconds_fast,timing_scope='Development-only implementation diagnostic on recorded states, not a confirmation endpoint. No cross-call cache.')
(P/'fast_bound_validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
