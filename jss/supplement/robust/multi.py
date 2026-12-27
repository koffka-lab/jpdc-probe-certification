"""Multiple prespecified mixtures on one fixed vector of action risks."""
import csv
from pathlib import Path
from functools import lru_cache
from math import sqrt
import numpy as np
from scipy.special import betaln
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent
N = 400
BS = 4
CAPS = [480,960,3840]
EPS = .20
ALPHA = .05
FRACTIONS = [.05,.20,.40,.60,.80,.95,.995]
METHODS = ['separate_cs','separate_bet','logged_bet','action_cs']


def require(condition,label):
    if not np.all(condition):
        raise ValueError(label)


def targets(k,d):
    if d==0:
        return np.full((1,k),1/k)
    return np.vstack([(1-r)/k + r*np.eye(k) for r in .70*np.arange(1,d+1)/d])


@lru_cache(None)
def jeffreys(m):
    # n is counted in completed batches. A table row indexes f raw failures.
    # In any call only f <= n is used. Set all other entries to one.
    steps = max(CAPS)//(BS*m)
    u = np.ones((steps+1,BS*steps+1))
    # Chunk to keep the root calculation small, including for the pooled test.
    for lo in range(1,steps+1,48):
        ix = np.arange(lo,min(steps+1,lo+48))
        ii,jj = np.nonzero(np.arange(BS*ix[-1]+1)[None,:] < BS*ix[:,None])
        n = BS*ix[ii]
        f = jj
        low = f/n
        high = np.ones(len(low))
        val = betaln(f+.5,n-f+.5)-np.log(np.pi)+np.log(ALPHA/m)
        for _ in range(52):
            p = (low+high)/2
            over = val > f*np.log(p)+(n-f)*np.log1p(-p)
            low = np.where(over,low,p)
            high = np.where(over,p,high)
        u[ix[ii],jj] = high
    require(np.diff(u,axis=1)>=-1e-12,'failure monotonicity')
    require(np.diff(u,axis=0)<=1e-12,'zero-failure continuation monotonicity')
    return u


def count(y):
    # Input shape (block, trial, variable), output includes time zero.
    b,n,k = y.shape
    f = y.reshape(b,n//BS,BS,k).sum(axis=2,dtype=np.int32).cumsum(axis=1,dtype=np.int32)
    return np.pad(f,((0,0),(1,0),(0,0)))


def alarms(high,low):
    return np.minimum.accumulate(high,axis=1)<=EPS, low>EPS+1e-12


def betting(hits,misses,large,small):
    # For logged tests, hits and misses are failure counts at the focused
    # action and all other actions. A uniform policy has the same ratio for both.
    n = BS*np.arange(hits.shape[1])[None,:,None]
    a = np.zeros_like(hits,dtype=float)
    b = np.zeros_like(a)
    for v in FRACTIONS:
        stake = v/(large-EPS)
        good = np.log1p(stake*EPS)
        bad = np.log1p(stake*(EPS-large))-good
        other = np.log1p(stake*(EPS-small))-good
        adjust = hits*bad+misses*other
        # Clipping at 1e20 exceeds every boundary times the grid size.
        # This changes no threshold comparisons and prevents overflow.
        a += np.exp(np.minimum(n*good+adjust,46.))
        b += np.exp(np.minimum(n[:,-1:]*good+adjust,46.))
    return np.maximum.accumulate(a/len(FRACTIONS),axis=1),b/len(FRACTIONS)


def cost(pass_by,impossible,separate,all_required):
    # A crossed boundary is retained. Future terminal maxima cannot increase.
    fail = impossible & ~pass_by
    n = pass_by.shape[1]-1
    require(~np.any(fail[:,:-1]&~fail[:,1:]),'optimistic event monotonicity')
    require(~np.any(fail&pass_by[:,-1:]),'certificate removed')
    hit = np.any(pass_by,axis=1)
    require(hit==pass_by[:,-1,:],'nonretained pass')
    first = np.where(hit,pass_by.argmax(axis=1),n+1)
    ruled_out = np.where(fail.any(axis=1),fail.argmax(axis=1),n+1)
    resolved = np.minimum(np.minimum(first,ruled_out),n)
    require((first<=resolved)==hit,'screen changes individual approval')
    if all_required:
        end = np.minimum(first.max(axis=1),ruled_out.min(axis=1)).clip(max=n)
        require((first<=end[:,None]).all(axis=1)==hit.all(axis=1),'screen changes family approval')
        cutoff = np.minimum(first,end[:,None])
        hit = np.broadcast_to(hit.all(axis=1,keepdims=True),hit.shape)
    else:
        cutoff = resolved
    total = lambda x: BS*(x.sum(axis=1) if separate else x.max(axis=1))
    base = total(np.minimum(first,n))
    used = total(cutoff)
    require(used<=base,'screen extra charge')
    return hit,used,base


def evaluate(k,d,risk,uniform,route):
    w = targets(k,d)
    m = len(w)
    n = uniform.shape[0]
    row = np.arange(n)[:,None]
    ordinal = np.arange(max(CAPS))
    # The action stream is preassigned independently of outcomes.
    rr = ordinal//BS % k
    logged = np.minimum((route*k).astype(int),k-1)
    per = (uniform < risk[:,rr])[:,:,None] & (rr[:,None]==np.arange(k))
    shared = (uniform < risk[row,logged])[:,:,None] & (logged[:,:,None]==np.arange(k))
    h = count(per)
    size = np.vstack((np.zeros((1,k),int),np.eye(k,dtype=int)[rr[::BS]].cumsum(axis=0)))
    act = np.minimum.accumulate(jeffreys(k)[size,h],axis=1)
    rect = act @ w.T
    # One independent stream per target. Disjoint columns of underlying draws.
    r = route.reshape(n,-1,m)
    ids = np.zeros_like(r,dtype=int)
    for cut in np.cumsum(w,axis=1)[:,:-1].T:
        ids += r>=cut
    sep = count(uniform.reshape(n,-1,m) < risk[row[:,:,None],ids])
    logf = count(shared)
    chosen = w.argmax(axis=1)
    hot = logf[:,:,chosen]
    other = logf.sum(axis=2,keepdims=True)-hot
    if m==1:
        require(hot+other==sep,'uniform logger coupling')
    maximum = k*w.max(axis=1)
    minimum = k*w.min(axis=1)
    truth = risk @ w.T
    for b in CAPS:
        t = b//BS
        q = t//m
        require(q*m==t,'unequal quotas')
        f = sep[:,:q+1]
        single = betting(f,0.,1.,1.)
        pooled = betting(hot[:,:t+1],other[:,:t+1],maximum,minimum)
        best = np.minimum(act[:,:t+1],jeffreys(k)[size[t],h[:,:t+1]]) @ w.T
        for together in (False,True):
            div = 1 if together else m
            u = jeffreys(div)
            tests = [alarms(u[np.arange(q+1)[None,:,None],f],u[q,f]),
                     (single[0]>=div/ALPHA,single[1]<div/ALPHA-1e-10),
                     (pooled[0]>=div/ALPHA,pooled[1]<div/ALPHA-1e-10),
                     alarms(rect[:,:t+1],best)]
            for index,(passed,impossible) in enumerate(tests):
                approved,spend,base = cost(passed,impossible,index<2,together)
                require(base<=b,'cap exceeded')
                if m==1 and index==1:
                    check1 = approved,spend
                if m==1 and index==2:
                    require(approved==check1[0],'identical tests disagree')
                    require(spend==check1[1],'identical costs disagree')
                unsafe = truth>EPS+1e-12
                yield (k,m,b,int(together),index), np.column_stack((
                    approved.sum(axis=1),approved.all(axis=1),spend,base,
                    (approved & unsafe).any(axis=1),(approved & unsafe).sum(axis=1),
                    (~unsafe).sum(axis=1)))


def estimate(x):
    delta = x.astype(float)
    mu = delta.mean()
    radius = student.ppf(.975,N-1)*delta.std(ddof=1)/sqrt(N)
    return mu,mu-radius,mu+radius


def save(name,header,rows):
    with (ROOT/name).open('w',newline='') as stream:
        out = csv.writer(stream,lineterminator='\n')
        out.writerow(header.split())
        for row in rows:
            out.writerow([format(a,'.12g') if isinstance(a,float) else a for a in row])


def main():
    data = {}
    risks = []
    for k in (2,3,5):
        g = np.random.Generator(np.random.PCG64(8773000+k))
        library = np.array([np.full(k,.04),np.full(k,.15),np.linspace(.02,.32,k),np.full(k,.25)])
        category = g.integers(4,size=N)
        risks.append(category)
        risk = library[category]
        u = g.random((N,max(CAPS)))
        r = g.random((N,max(CAPS)))
        for d in (0,1,2,4):
            for i in range(0,N,40):
                for key,v in evaluate(k,d,risk[i:i+40],u[i:i+40],r[i:i+40]):
                    data.setdefault(key,[]).append(v)
            print('completed',k,len(targets(k,d)),flush=True)
    data = {key:np.concatenate(v).astype(np.int16) for key,v in data.items()}
    order = sorted(data)
    np.savez_compressed(ROOT/'blocks.npz',keys=np.array(order),rows=np.stack([data[j] for j in order]),
                        risk_class=np.stack(risks),methods=np.array(METHODS))
    summary,contrasts = [],[]
    for key in order:
        k,m,b,a,i = key
        group = [k,m,b,'all' if a else 'individual']
        x = data[key]
        require(x.shape==(N,7),'replicate count')
        summary.append(group+[METHODS[i],N,x[:,0].mean(),x[:,0].mean()/m,
                       x[:,1].mean(),x[:,2].mean(),x[:,3].mean(),x[:,4].sum(),x[:,5].sum(),
                       x[:,6].mean()])
        if i==3:
            for j in (0,1,2):
                y = data[k,m,b,a,j]
                delta = x-y
                contrasts.append(group+[METHODS[j],*estimate(delta[:,0]/m),*estimate(delta[:,1]),
                                 *estimate(delta[:,2]),sum(delta[:,0]>0),sum(delta[:,0]<0)])
    save('summary.csv','K M budget release method blocks mean_approved approval_fraction all_pass mean_calls unscreened_calls false_any_blocks false_targets mean_safe_targets',summary)
    save('differences.csv','K M budget release control delta_fraction lo_fraction hi_fraction delta_all lo_all hi_all delta_calls lo_calls hi_calls more_yield less_yield',contrasts)
    print(len(summary),'method cells and',len(contrasts),'paired comparisons')


if __name__=='__main__':
    main()
