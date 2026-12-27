"""Post hoc upper envelope on power. No fitted or chosen policy enters the bound."""
from pathlib import Path
from math import factorial,log
from functools import lru_cache
from scipy.special import betaln
import numpy as np
import pandas as pd
from queues import data,eligible
P=Path(__file__).resolve().parent
N=768
fac=[factorial(i) for i in range(2*N+1)]
def cutoff(n):
    # M(1/4) >= 120 with empirical mean below 1/4.
    def test(f):
        s=n-f
        return fac[2*f]*fac[2*s]>=120*(3**s)*fac[n]*fac[f]*fac[s]
    l,r=-1,(n-1)//4+1
    while r>l+1:
        m=(l+r)//2
        if test(m):l=m
        else:r=m
    f=np.arange((n-1)//4+1)
    v=betaln(.5+f,.5+n-f)-betaln(.5,.5)-f*log(.25)-(n-f)*log(.75)
    assert np.array_equal(v>=log(120),f<=l)
    return l
cross=[-1]+[cutoff(n) for n in range(1,N+1)]
@lru_cache(None)
def mass(k,d):
    # Largest failure count capable of crossing by N. Larger states cannot return.
    a=[1]+[0]*max(cross)
    y=np.zeros(N+1)
    den=1;hit=0
    for n in range(1,N+1):
        den*=d
        for f in range(min(n,len(a)-1),-1,-1):
            a[f]=(d-k)*a[f]+(k*a[f-1] if f else 0)
        j=cross[n]+1
        passing=sum(a[:j])
        a[:j]=[0]*j
        hit=hit*d+passing
        y[n]=passing/den
    assert 0<=hit<=den and abs(hit/den-y.sum())<3e-15
    return y
rows=[]
for case in ('sql','webp'):
    pop=data(case)
    good=eligible(case)
    for i,r in enumerate(pop):
        counts=r.sum(-1)
        m=[mass(int(k),r.shape[-1]) for k in counts]
        law=np.convolve(np.convolve(m[0],m[1])[:N+1],m[2])[:N+1]
        upper=law.sum()
        assert upper<=min(a.sum() for a in m)+2e-14
        rows.append((case,i,int(good[i]),*[a.sum() for a in m],upper))
df=pd.DataFrame(rows,columns='workload id eligible A_by_768 B_by_768 C_by_768 sum_by_768'.split())
df.to_csv(P/'power.csv',index=False)
print('C count 298, single-gate pass by 768:',mass(298,1197).sum())
print('Upper bound on joint pass for eligible near cases, range:')
ids=pd.read_csv(P/'codec_settings.csv').query('eligible==1 and near==1').configuration
x=df[(df.workload=='webp')&df.id.isin(ids)]
assert len(x)==18
print(x.sum_by_768.min(),x.sum_by_768.max())
