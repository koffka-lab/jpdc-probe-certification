"""Two exact checks for mandatory configuration ceilings. Python standard library."""
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from math import factorial as fact, comb

if not __debug__:
    raise SystemExit("Use Python without -O for the assertions")

@lru_cache(None)
def upper(n,f):
    """Enclose the upper Jeffreys endpoint at per-action alpha=1/40."""
    if n==f:
        return (F(1),F(1))
    # M(q) <= 40 iff q**f * (1-q)**(n-f) >= threshold.
    threshold=F(fact(2*f)*fact(2*n-2*f),40*4**n*fact(f)*fact(n-f)*fact(n))
    l,r=F(f,n),F(1)
    for _ in range(64):
        q=(l+r)/2
        if q**f*(1-q)**(n-f)>=threshold:
            l=q
        else:
            r=q
    assert r-l<=F(1,2**64)
    return (l,r)

def interval(counts):
    n=f=0
    left=right=F(1)
    for y in counts:
        n+=16
        f+=y
        l,r=upper(n,f)
        left,right=min(left,l),min(right,r)
    return (left,right)

def gate(pair,w,tau,eps):
    local=[all(z[i]<=tau for z in pair) for i in (0,1)]
    mean=[sum(w[j]*pair[j][i] for j in (0,1)) for i in (0,1)]
    assert local[0]==local[1] and (mean[0]<=eps)==(mean[1]<=eps)
    return local[0],mean[0]<=eps

def verify():
    # K=2, h=16, m=2, budget five batches. Fixed p=.02.
    p=F(1,50)
    s=(1-p)**32
    d=32*p*(1-p)**47
    w=(F(1,2),F(1,2))
    tau,eps=F(23,100),F(19,100)
    z=upper(32,0)
    assert z[1]<=eps<tau<min(upper(16,0)[0],upper(32,1)[0])
    assert gate([upper(32,1),upper(48,0)],w,tau,eps)==(False,True)
    assert gate([upper(32,0),upper(48,2)],w,tau,eps)==(True,False)
    # Every locked order covering all five batches has a (2,3) split,
    # or has an action with fewer than two batches and cannot pass.
    # The two-batch action must have zero failures. Enumerate all other
    # histories of the three-batch action using exact integer masses.
    probs=[comb(16,k)*49**(16-k) for k in range(17)]
    assert sum(probs)==50**16
    successes=recoveries=0
    for a,b,c in product(range(17),repeat=3):
        passes=all(gate([z,interval((a,b,c))],w,tau,eps))
        assert passes==(a+b==0 or (a+b==1 and c==0))
        if passes:
            mass=probs[a]*probs[b]*probs[c]
            if a+b==0: successes+=mass
            else: recoveries+=mass
    assert F(successes,50**48)==s and F(recoveries,50**48)==d
    values=[s**2+s*d if seq.count('A') in (2,3) else F(0)
            for seq in product('AB',repeat=5)]
    assert len(values)==32 and values.count(max(values))==20
    assert s*s+2*s*d-max(values)==s*d
    print("locked, adaptive, gain",*(float(x) for x in (max(values),s*s+2*s*d,s*d)))
    # The failure-free branch of an adaptive selector can be misleading.
    w=(F(3,10),F(7,10))
    for outcomes,expected,passes in [((0,0,0,0),"BABB",False),((0,1,0,0),"BABA",True)]:
        counts=[[],[]]
        seq=""
        for y in outcomes:
            bounds=[interval(c) for c in counts]
            assert not all(gate(bounds,w,F(1,4),F(1,5)))
            opp=[interval([16-k for k in c]) for c in counts]
            priorities=[[w[i]*max(F(0),bounds[i][j]+opp[i][j]-1)
                         for j in (0,1)] for i in (0,1)]
            idx=int(priorities[1][0]>priorities[0][1])
            assert priorities[idx][0]>priorities[1-idx][1]
            seq+="AB"[idx]
            counts[idx].append(y)
        ends=[interval(c) for c in counts]
        assert seq==expected and gate(ends,w,F(1,4),F(1,5))==(passes,True)
        print(seq, [round(float(v[1]),7) for v in ends], "passes",passes)
    print("PASS. Exact binomial masses and 64-step rational endpoint enclosures.")

if __name__=="__main__":
    verify()
