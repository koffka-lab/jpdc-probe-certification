"""Numerical checks, asymptotic examples, pooled repricing and an explicit loss witness."""
from experiment import *
import pandas as pd
from itertools import product
from math import log,exp,expm1
from scipy.optimize import brentq
from scipy.special import betaln
import json
def cold():
    out=[]
    for k in (2,3,5,8):
        alpha=.05/k
        # U(n,0) by a cumulative log recurrence, checked against the implementation.
        ix=np.arange(1,1200001,dtype=float)
        U=np.r_[1.,-np.expm1((log(alpha)+np.log1p(-.5/ix).cumsum())/ix)]
        for t in (1,35,100,1000,10000,100000):
            assert abs(U[t]-lib.endpoint(t,0,alpha))<2e-12
        inv=lambda v: int(np.searchsorted(-U,-v))
        for e in (.025,.01,.005,.001,.0001):
            n=inv(e); high=k*n; low=inv(k*e)
            assert high+1<len(U)
            seq=U[low:high+1]
            # Every feasible allocation must use only this range. Balance by pairwise exchanges.
            assert np.min(np.diff(seq,2))>0
            J=next(b for b in range(k*(n-1)+1,high+1) if ((k-b%k)*U[b//k]+b%k*U[b//k+1])/k<=e)
            m,M=0,J
            while m<M:
                b=(m+M)//2
                if U[b//k]+(k-1)*U[b]<=k*e: M=b
                else:m=b+1
            assert U[M//k]+(k-1)*U[M]<=k*e and U[(M-1)//k]+(k-1)*U[M-1]>k*e
            out.append([k,e,J,M,J/M,k*k/(2*k-1),low,k*low])
    pd.DataFrame(out,columns='K epsilon joint budget ratio limit first_feasible_count zero_floor'.split()).to_csv(O/'gap.csv',index=False)
def audit():
    rng=np.random.default_rng(189839);err=0;tests=0;nr=0
    for k in (2,3,4,5,6):
      for case in range(120):
        w=rng.dirichlet(np.ones(k));c=rng.integers(1,5,k,dtype=np.int32)
        b=int(rng.integers(1,12)); eps=rng.uniform(.035,.6)
        a=.05/k
        val=np.ones((k,b+1))
        for j in range(k):
            n=int(rng.integers(0,26));f=int(rng.integers(0,n+1))
            for h in range(b+1):
                u=lib.endpoint(n+h,f,a)
                if n+h>f:
                    def eq(p):
                        return betaln(f+.5,n+h-f+.5)-log(np.pi)+log(a)-f*np.log(p)-(n+h-f)*np.log1p(-p)
                    root=brentq(eq,max(1e-16,f/(n+h)),1-1e-15,xtol=2e-14)
                    err=max(err,abs(root-u));nr+=1
                val[j,h]=w[j]*u
            val[j]=np.minimum.accumulate(val[j])
        v=lib.bound(k,b,c,val,eps,2)
        m=lib.bound(k,b,c,val,eps,1)
        z=lib.bound(k,b,c,val,eps,0)
        exact=b+1
        def visit(j,charged,sub):
            nonlocal exact,tests
            if j==k:
                tests+=1
                if sub<=eps+1e-12: exact=min(exact,charged)
                return
            for dd in range((b-charged)//int(c[j])+1):
                visit(j+1,charged+dd*int(c[j]),sub+val[j,dd])
        visit(0,0,0)
        assert 0<=z<=m<=v==exact
    assert err<1e-10
    return dict(states=600,allocations=tests,roots=nr,max_error=err)
def pricing():
    # Supplementary stress test of the conditional Laplace-price lemma.
    # Predictable action selections, label rates and costs correlated through choice.
    rng=np.random.default_rng(198230)
    n=20000; steps=200;delta=.01
    lam=np.array([.025,.05,.1,.2,.4]);pen=np.log(len(lam)/delta)/lam
    # random cost = 1 + 4 Bernoulli(r); rates given the action
    r=np.array([.15,.45,.8]);v=-np.log((1-r[:,None])*np.exp(-lam)+r[:,None]*np.exp(-5*lam))/lam
    cash=np.zeros(n);charge=np.zeros((n,len(lam)));bad=np.zeros(n,bool);seen=[]
    for t in range(1,steps+1):
        arm=np.where(cash>t*3,0,np.where(cash<t*2,2,1))
        charge+=v[arm]
        cash+=1+4*(rng.random(n)<r[arm])
        lo=np.maximum(0.,np.max(charge-pen,axis=1))
        bad |= lo>cash+1e-10
        if t in (10,50,100,200):
            seen.append([n,t,cash.mean(),lo.mean(),int(bad.sum()),delta])
    pd.DataFrame(seen,columns='paths step mean_realized mean_lower crossings_to_date delta'.split()).to_csv(O/'price.csv',index=False)
def shared():
    d=np.load(O/'blocks.npz'); X=d['trace']
    a=X[...,3,:,2]-X[...,2,:,2]
    # On every path, the no-screen rule charges until the next batch no longer fits.
    assert np.min(X[...,3,:,2]-X[...,0,:,2])>=0
    witness=X[22,1,2,0,[2,3]]
    assert np.array_equal(witness[:,:,2].sum(-1),[4,3])
    pd.DataFrame(np.column_stack((np.arange(1,13),witness[0],witness[1])),columns=['request']+[m+'_'+z for m in ['budget','joint'] for z in ['tokens','batches','pass','allowance']]).to_csv(O/'witness.csv',index=False)
    # Verify actual lower threshold for initial pass under warm zero-failure histories.
    min_cost=[]
    for k in (2,3,5):
        w=np.arange(k,0,-1,dtype=float);w/=w.sum()
        c=np.array([1+i%3 for i in range(k)],np.int32)
        for warm in [0,1]:
            b=80
            g=w[:,None]*np.array([lib.endpoint(S*(r+warm),0,.05/k) for r in range(b+1)])[None,:]
            min_cost.append([k,warm,S*lib.bound(k,b,c,g,.2,2)])
    return dict(loss_blocks=int((a.sum(-1)<0).sum()),loss_requests=int((a<0).sum()),minimum_tokens=min_cost)
if __name__=='__main__':
    cold();pricing();results=dict(**audit(),**shared())
    (O/'verification.json').write_text(json.dumps(results,indent=2)+'\n')
    print(results)
