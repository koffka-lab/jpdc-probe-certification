import sys,json,time
from pathlib import Path
import numpy as np
from scipy.special import betaln
from scipy.optimize import brentq
sys.path.insert(0,str(Path(__file__).resolve().parent));from controller import v
from bounds_core import upper,required_counts
from pooled import pooled_bound,LAM
rng=np.random.default_rng(20261201);checks=0;worst=0.;examples=[]
for rep in range(100):
 C=2;cost=rng.uniform(1,8,(C,2));n=rng.integers(0,700,(C,2));p=rng.uniform(.5,.9,(C,1));j=rng.binomial(n,p);k=rng.binomial(j,rng.uniform(.01,.35,(C,2))/p);z=np.zeros((C,2),int)
 s=v.State(z.copy(),z.copy(),z.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));v.update(s,n,j,k,cost)
 B=int(rng.integers(10,180));a=float(rng.choice([.2,.4,.5]));m=np.arange(B+1);eta=.04/(3*C)
 U=[np.maximum(s.lo[:,i,None],np.minimum(s.up[:,i,None],upper(s.n[:,i,None]+m,s.k[:,i,None]+np.zeros((C,len(m)),int),eta))) for i in range(2)]
 good=(1-a)*U[0][:,:,None]+a*U[1][:,None,:]<=.15+1e-8
 pL=np.maximum(0,s.lo[:,2]-1e-8);d=1-np.log1p(pL[:,None,None]*np.expm1(-LAM[None,None,:]*(cost[:,:,None]-1)))/LAM
 vals=[]
 for t in range(len(LAM)):
  vv=m[None,:,None]*d[:,0,t,None,None]+m[None,None,:]*d[:,1,t,None,None]
  exact=np.min(np.where(good,vv,np.inf),axis=(1,2));vals.append(exact.sum())
 lb,meta=pooled_bound(s,a,cost,B);err=np.max(np.array(meta['priced'])-vals);assert err<1e-6,(rep,err);worst=max(worst,err);checks+=len(LAM)
 # Direct expectation confirms every adaptive-observation e-factor is <=1.
 for truep in [pL,(pL+1)/2,np.ones(C)]:
  expectation=np.exp(LAM[None,None,:]*(d-1))*(1-truep[:,None,None]+truep[:,None,None]*np.exp(-LAM[None,None,:]*(cost[:,:,None]-1)))
  assert expectation.max()<=1+1e-12;checks+=expectation.size
 # Marginal inverse counts do not exceed any feasible vector.
 old=required_counts(s.n,s.k,s.up[:,:2],s.lo[:,:2],a,B)
 for c in range(C):
  x,y=np.where(good[c]);assert np.all(x>=old[c,0]) and np.all(y>=old[c,1]);checks+=2
# Independently solve raw roots, checking optimistic numerical direction.
for n in range(1,250,7):
 for k in sorted(set([0,n//5,n//2,n-1,n])):
  eta=.04/384;z=betaln(k+.5,n-k+.5)-betaln(.5,.5)+np.log(eta)
  def f(x):return z-(k*np.log(x) if k else 0)-((n-k)*np.log1p(-x) if n>k else 0)
  exact=1. if k==n else brentq(f,max(k/n,1e-14),1-1e-14,xtol=1e-14)
  computed=float(upper(np.array(n),np.array(k),eta));assert computed<=exact+2e-13 and exact-computed<2e-9,(n,k,computed,exact);checks+=1
# Closed-form asymptotic separation of joint and independent evidence floors.
eps=.15;ratio=np.log1p(-2*eps)/np.log1p(-eps)
for L in [20,50,100,200,500]:
 eta=np.exp(-L);N=np.arange(0,int(2*L/(-np.log1p(-eps)))+100);uu=upper(N,np.zeros_like(N),eta);D=int(np.flatnonzero(uu<=2*eps)[0]);J=min(int(i+np.flatnonzero(uu<=2*eps-uu[i])[0]) for i in range(len(N)) if np.any(uu<=2*eps-uu[i]));examples.append(dict(log_inverse_eta=L,marginal=2*D,joint=J,ratio=J/(2*D)))
result=dict(status='PASS',assertions=checks,max_relaxation_excess=worst,limiting_joint_marginal_ratio=float(ratio),floor_examples=examples)
Path('optimized_completion/mathematical_validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
