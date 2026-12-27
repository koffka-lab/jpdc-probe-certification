#!/usr/bin/env python3
"""Independent ledger checks and sample reconstruction without importing multi.py."""
import csv
from functools import lru_cache
from math import log,log1p,lgamma,pi,isclose
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from scipy.stats import t

HERE = Path(__file__).resolve().parent


def test(x):
    if not np.all(x):
        raise RuntimeError('replication check failed')


def close(x,y):
    test(isclose(float(x),float(y),rel_tol=1e-9,abs_tol=1e-10))


def csvrows(name):
    with (HERE/name).open() as h:
        return list(csv.DictReader(h))


def verify_tables(data,methods):
    summaries = csvrows('summary.csv')
    differences = csvrows('differences.csv')
    test(len(summaries)==len(data)==288 and len(differences)==216)
    for r in summaries+differences:
        s = (int(r['K']),int(r['M']),int(r['budget']),int(r['release']=='all'))
        _,m,b,a = s
        if 'method' in r:
            z = data[(*s,methods.index(r['method']))]
            test(z.shape==(400,7))
            test((z[:,0]==m)==z[:,1])
            test(z[:,0]<=m)
            test((z[:,2]<=z[:,3])&(z[:,3]<=b)&(z[:,2]>=0))
            test((z[:,2:4]%4)==0)
            test((z[:,4]==1)==(z[:,5]>0))
            test((z[:,0]-z[:,5]<=z[:,6]) & (z[:,5]<=m-z[:,6]))
            if a:
                test(z[:,0]==m*z[:,1])
            for field,val in zip(('blocks','mean_approved','approval_fraction','all_pass','mean_calls',
                                  'unscreened_calls','false_any_blocks','false_targets','mean_safe_targets'),
                                 (400,z[:,0].mean(),z[:,0].mean()/m,z[:,1].mean(),z[:,2].mean(),
                                  z[:,3].mean(),z[:,4].sum(),z[:,5].sum(),z[:,6].mean())):
                close(val,r[field])
        else:
            d = data[(*s,3)]-data[(*s,methods.index(r['control']))]
            for key,v in zip(('fraction','all','calls'),(d[:,0]/m,d[:,1],d[:,2])):
                avg = v.mean()
                rad = v.std(ddof=1)*t.isf(.025,399)/20
                for h,y in zip(('delta_','lo_','hi_'),(avg,avg-rad,avg+rad)):
                    close(r[h+key],y)
            close(np.sum(d[:,0]>0),r['more_yield'])
            close(np.sum(d[:,0]<0),r['less_yield'])


@lru_cache(None)
def upper(n,f,d):
    if f==n:
        return 1.
    def fun(z):
        return (lgamma(f+.5)+lgamma(n-f+.5)-lgamma(n+1)-log(pi)
                +log(.05/d)-f*log(z)-(n-f)*log1p(-z))
    return brentq(fun,max(f/n,1e-16),1-1e-15)


def bet(x,D,bound):
    # Multiply factors along individual trials with no two-value count shortcut.
    l = np.array([.05,.2,.4,.6,.8,.95,.995])/(D-.2)
    w = np.cumsum(np.log1p((.2-x[:,None])*l),axis=0)[3::4]
    w = np.vstack([np.zeros(7),w])
    suffix = np.arange(len(x),-1,-4)[:,None]*np.log1p(.2*l)
    passes = lambda z: np.exp(np.minimum(z,40)).sum(axis=1)>=7*bound
    return np.maximum.accumulate(passes(w)),passes(w+suffix)


def crossing(x):
    return int(np.flatnonzero(x)[0]) if np.any(x) else len(x)


def independent_sample(data,choices):
    checked = 0
    for ik,k in enumerate((2,3,5)):
        g = np.random.default_rng(8773000+k)
        kinds = g.integers(4,size=400)
        test(kinds==choices[ik])
        u = g.random((400,3840))
        routing = g.random((400,3840))
        # First block of each profile, maximum family size and middle cap.
        for group in range(4):
            i = int(np.flatnonzero(kinds==group)[0])
            p = np.array([np.repeat(.04,k),np.repeat(.15,k),np.linspace(.02,.32,k),
                          np.repeat(.25,k)])[group]
            b,m = 960,4*k
            w = np.array([(1-r)*np.ones(k)/k+r*unit for r in [.175,.35,.525,.70]
                          for unit in np.eye(k)])
            actions = np.repeat(np.arange(b//4)%k,4)
            fail = u[i,:b]<p[actions]
            bounds = np.ones((b//4+1,k))
            optimistic = bounds.copy()
            n,f = np.zeros(k,int),np.zeros(k,int)
            for j in range(b//4+1):
                if j:
                    a = actions[4*j-1]
                    n[a] += 4
                    f[a] += fail[4*j-4:4*j].sum()
                    bounds[j] = bounds[j-1]
                    bounds[j,a] = min(bounds[j,a],upper(n[a],f[a],k))
                # Explicitly check last attainable endpoints, retaining previous minima.
                optimistic[j] = np.minimum(bounds[j],[upper(b//k,ff,k) for ff in f])
            logact = (k*routing[i,:b]).astype(int)
            yy = u[i,:b]<p[logact]
            for all_only in (0,1):
                d = 1 if all_only else m
                for method in range(4):
                    sent = []
                    dead = []
                    last = b//(4*m) if method<2 else b//4
                    for j,weights in enumerate(w):
                        if method<2:
                            assigned = np.searchsorted(weights.cumsum(),routing[i,j:b:m])
                            y = u[i,j:b:m]<p[assigned]
                        if method==0:
                            seen = [0,*np.cumsum(y)[3::4]]
                            raw = [upper(4*z,ff,d) for z,ff in enumerate(seen)]
                            yes = np.minimum.accumulate(raw)<=.2
                            can = np.array([upper(b//m,ff,d) for ff in seen])<=.2
                        elif method==1:
                            yes,can = bet(y,1.,d/.05)
                        elif method==2:
                            yes,can = bet(yy*k*weights[logact],k*weights.max(),d/.05)
                        else:
                            yes,can = bounds@weights<=.2,optimistic@weights<=.2
                        sent.append(crossing(yes))
                        dead.append(crossing((~yes)&(~can)))
                    sent = np.array(sent)
                    dead = np.array(dead)
                    stop = np.minimum(sent,dead)
                    test(np.all(stop<=last))
                    passed = sent<=last
                    if all_only:
                        stop = np.minimum(sent,min(dead.min(),sent.max()))
                        passed[:] = passed.all()
                    reduce = sum if method<2 else max
                    bad = w@p>.2+1e-10
                    expected = [passed.sum(),passed.all(),4*reduce(stop),
                                4*reduce(np.minimum(sent,last)),(bad&passed).any(),(bad&passed).sum(),(~bad).sum()]
                    test(data[k,m,b,all_only,method][i]==np.array(expected))
                    checked += 1
    return checked


if __name__=='__main__':
    with np.load(HERE/'blocks.npz',allow_pickle=False) as d:
        rows = {tuple(k):r for k,r in zip(d['keys'],d['rows'])}
        verify_tables(rows,d['methods'].tolist())
        print('Checked all 288 summary rows and 216 paired comparisons.')
        print('Independently rebuilt',independent_sample(rows,d['risk_class']),'block and method records.')
