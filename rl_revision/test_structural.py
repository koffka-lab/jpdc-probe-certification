import sys
from pathlib import Path
import numpy as np
from scipy.special import betaln
sys.path.insert(0,str(Path(__file__).parent))
import prototype as p
v=p.v
checks=0
for n in range(1,41):
 k=np.arange(n+1);nn=np.full_like(k,n);_,u=v.confidence(nn,k,.04/6)
 assert np.all(np.diff(u)>=-2e-12)
 _,un=v.confidence(nn+1,k,.04/6);assert np.all(un<=u+2e-12);checks+=2*(n+1)
# Compare inverse counts with explicit upper-endpoint search, including lower-bound constraints.
rng=np.random.default_rng(203)
for _ in range(120):
 n=rng.integers(10,100,(2,2));k=rng.binomial(n,rng.uniform(.01,.5,(2,2)));lo,up=v.confidence(n,k,.04/6);req=p.required_counts(n,k,up,lo,.2,100)
 for c in range(2):
  for i,w in enumerate([.8,.2]):
   theta=(.15-(1-w)*lo[c,1-i])/w
   _,us=v.confidence(n[c,i]+np.arange(101),np.full(101,k[c,i]),.04/6);us=np.minimum(up[c,i],us)
   good=np.flatnonzero(us<=theta+1e-10);expected=int(good[0]) if len(good) else 101
   assert req[c,i]==expected,(req[c,i],expected,n,k,theta);checks+=1
# Strictly stronger than sunk-cost-only futility: positive budget and positive gain remain,
# but a near-boundary observed action cannot be certified within five further observations.
n=np.array([[3000,100],[3000,100]]);k=np.array([[90,60],[90,60]]);lo,up=v.confidence(n,k,.04/6);D=p.required_counts(n,k,up,lo,.2,5).sum();assert D>5
print('PASS',checks,'monotonicity/inverse-count assertions; strict screening example D=',D)
