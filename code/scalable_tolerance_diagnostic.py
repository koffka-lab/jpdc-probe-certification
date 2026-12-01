"""Reproduce the pilot absolute-tolerance failure; never used by the corrected controller."""
import os
os.sched_setaffinity(0,{0})
from scalable_acquisition import *
import pandas as pd
rows=[]
for C in [2,128,2048]:
 for block in range(30):
  rng=np.random.default_rng(31000+block);nn=rng.integers(100,3000,(C,2));jj=rng.binomial(nn,.7);kk=rng.binomial(jj,np.array([.04,.5]));s=State(nn,jj,kk,np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));bounds(s);e=environment(C,'heterogeneous')
  for kind in ['variance','deficit']:
   for restricted in [False,True]:
    A,B,g=source_arrays(s,.2,np.array(e['costs']),np.array(e['weights']),np.full(C,50),np.ones(C,bool),kind,restricted);u,info=fractional_search(A,B,g);v,fine=fractional_search(A,B,g,tol=1e-20)
    def objective(z):
     ix=np.abs(g-z[:,None]).argmin(1);return A[np.arange(C),ix].sum()/B[np.arange(C),ix].sum()
    a,b=objective(u),objective(v);rows.append(dict(C=C,block=block,kind=kind,restricted=restricted,relative_loss=(b-a)/max(b,1e-300),different_coordinates=int(np.sum(abs(u-v)>1e-10)),default_iterations=info['iterations'],tight_iterations=fine['iterations']))
(OUT/'analysis').mkdir(exist_ok=True);pd.DataFrame(rows).to_csv(OUT/'analysis/search_tolerance_sensitivity.csv',index=False)
print(pd.DataFrame(rows).groupby(['C','kind']).relative_loss.max())
