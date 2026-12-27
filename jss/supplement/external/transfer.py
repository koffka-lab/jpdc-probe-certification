"""Conditional CPython resampling. Run this file with --save to regenerate tables."""
import argparse, csv, hashlib, math
from functools import lru_cache
import numpy as np
from scipy.special import betaln
from scipy.stats import t
from verify import ROOT, RELEASES, table, summarize

H, N, K, BLOCKS = 16, 1536, 6, 256
EPS, TAU, A = .15, .25, .025
INF = N + 1
CAPS = [384, 768, 1536]
NAMES = ['direct', 'switch', 'switch_unscreened']


def population():
    for line in (ROOT/'TRANSFER.sha256').read_text().splitlines():
        digest, fname = line.split('  ')
        assert hashlib.sha256((ROOT/fname).read_bytes()).hexdigest() == digest
    rows = list(csv.DictReader((ROOT/'timing.csv').read_text().splitlines()))
    src = list(csv.DictReader((ROOT/'sources.csv').read_text().splitlines()))
    assert summarize(src, rows) == (ROOT/'summary.csv').read_text()
    runners = sorted({r['runner'] for r in rows})
    cells = {(v, r): {x['benchmark']: float(x['mean_s']) for x in rows
                      if x['release'] == v and x['runner'] == r} for v in RELEASES for r in runners}
    names = sorted(set.intersection(*(set(z) for z in cells.values())))
    a = np.array([[[cells[v,r][b] for b in names] for r in runners] for v in RELEASES])
    assert a.shape == (3, K, 99)
    y = a[1:] > 1.05*a[:-1]
    assert y.sum(axis=(1,2)).tolist() == [14, 18]
    assert np.all(y.mean(axis=2) < TAU) and np.all(y.mean(axis=(1,2)) < EPS)
    return y


@lru_cache(None)
def upper(n, f, alpha):
    if n == f:
        return 1.
    x, z = f/n, 1.
    d = math.lgamma(f+.5) + math.lgamma(n-f+.5) - math.lgamma(n+1) + math.log(alpha/math.pi)
    for _ in range(53):
        q = .5*(x+z)
        if d > f*math.log(q) + (n-f)*math.log1p(-q):
            z = q
        else:
            x = q
    return z


@lru_cache(None)
def need(f, pooled):
    # First raw crossing at this failure count. The ratio at q increases for n>f/q.
    h, lim, alpha = (H, EPS, A) if pooled else (1, TAU, A/K)
    for n in range((int(f/lim)//h+1)*h, N+1, h):
        if upper(n, f, alpha) <= lim:
            return n
    return INF


def threshold(q, alpha):
    # Independent test at fixed q without root-finding for the hitting-time audit.
    n, f = np.where(np.arange(int(N*q)+1)[None,:] < np.arange(N+1)[:,None]*q)
    z = betaln(f+.5, n-f+.5) + np.log(alpha/np.pi) - f*np.log(q) - (n-f)*np.log1p(-q)
    assert np.abs(z).min() > 1e-8
    ok = z > 0
    out = np.full(N+1, -1)
    np.maximum.at(out, n[ok], f[ok])
    assert np.all(ok == (f <= out[n])) and (np.diff(out) >= 0).all()
    return out


def bill(n):
    return H*((n+H-1)//H)


def run(y, a, occ, cap, mode, first, pooled):
    n, f, u = [0]*K, [0]*K, [1.]*K
    step = failures = 0
    aggregate = False
    while step < cap and not (aggregate and max(u) <= TAU):
        deficits = [0 if u[i] <= TAU else need(f[i], False)-n[i] for i in range(K)]
        crossing = step if aggregate else need(failures, True)
        end = cap if mode == 0 else min(cap, crossing)
        possible = crossing <= cap and sum(max(0, deficits[i]-int(occ[end,i]-occ[step,i]))
                                           for i in range(K)) <= cap-end
        # Independently derive residual minimum via direct threshold lookup.
        if not aggregate:
            earliest = int(np.searchsorted(pooled[::H], failures))*H
            assert earliest == crossing or (earliest > cap and crossing > cap)
        for i in range(K):
            assert (u[i] <= TAU) == (first[i] <= n[i])
            if u[i] > TAU:
                target = int(np.searchsorted(LOCAL, f[i]))
                assert deficits[i] == target-n[i]
        if mode != 2 and not possible:
            break
        routed = mode == 0 or not aggregate
        for _ in range(H):
            i = int(a[step]) if routed else u.index(max(u))
            bit = int(y[i,n[i]])
            n[i] += 1
            f[i] += bit
            step += 1
            u[i] = min(u[i], upper(n[i], f[i], A/K))
            if routed and not aggregate:
                failures += bit
            # With a retained pool pass, either mode can finish mid-batch.
            if aggregate and max(u) <= TAU:
                break
        if routed and not aggregate and upper(step, failures, A) <= EPS:
            aggregate = True
    ok = int(aggregate and max(u) <= TAU)
    return ok, bill(step), step, *n


def sample(pop):
    trace = np.empty((BLOCKS, 2, 3, 3, K+3), dtype=np.int16)
    for block in range(BLOCKS):
        rng = np.random.Generator(np.random.PCG64(93172000+block))
        idx = rng.integers(99, size=(K,N), dtype=np.int32)
        a = rng.integers(K, size=N, dtype=np.int32)
        occ = np.vstack([np.zeros(K,dtype=int), np.cumsum(a[:,None]==np.arange(K),axis=0)])
        for j in range(2):
            y = pop[j, np.arange(K)[:,None], idx]
            # Audit against full-path first hits, including approvals suppressed by no rule.
            prefix = np.column_stack((np.zeros(K, int), np.cumsum(y, axis=1)))
            good = prefix[:,1:] <= LOCAL[1:]
            L = np.where(good.any(1), good.argmax(1)+1, INF)
            F = np.cumsum(y[a,occ[np.arange(N),a]])[H-1::H]
            choices = np.flatnonzero(F <= POOL[H::H])
            P = (int(choices[0])+1)*H if choices.size else INF
            direct = max([P]+[int(np.searchsorted(occ[:,i], L[i])) for i in range(K)])
            switch = P + int(np.maximum(L-occ[min(N,P)],0).sum())
            for k, cap in enumerate(CAPS):
                for m in range(3):
                    z = run(y, a, occ, cap, m, L, POOL)
                    n = direct if m == 0 else switch
                    assert bool(z[0]) == (n <= cap) and z[1] <= cap and sum(z[3:]) == z[2]
                    if z[0]:
                        assert z[1] == H*math.ceil(n/H) and z[2] == n
                        assert np.array_equal(z[3:], occ[n] if m == 0 else np.maximum(occ[P],L))
                    elif m == 0:
                        # A failed direct path stops at the first boundary when
                        # extending with successes to the full cap cannot suffice.
                        used = occ[:cap+1:H]
                        local_f = prefix[np.arange(K), used]
                        exhausted = ((used < L) & (local_f > LOCAL[occ[cap]])).any(1)
                        exhausted |= (np.arange(0,cap+1,H) < P) & (np.r_[0,F[:cap//H]] > POOL[cap])
                        q = int(np.flatnonzero(exhausted)[0])*H
                        assert z[1] == z[2] == q and np.array_equal(z[3:], occ[q])
                    trace[block,j,k,m] = z
    D, S, U = [trace[:,:,:,i].astype(int) for i in range(3)]
    assert (S[...,0] >= D[...,0]).all() and (S[...,0] == U[...,0]).all()
    assert (S[...,1] <= U[...,1]).all()
    assert np.array_equal(S, U) and (S[...,0] == 1).all()  # property of these inputs
    assert (S[...,1][D[...,0]==1] <= D[...,1][D[...,0]==1]).all()
    return trace


def ci(x):
    h = t.ppf(.975, BLOCKS-1)*x.std(ddof=1)/np.sqrt(BLOCKS)
    return x.mean(), x.mean()-h, x.mean()+h


def tables(trace):
    out, paired = [], []
    def fmt(vals):
        return [f'{x:.9g}' if isinstance(x,float) else x for x in vals]
    for j in range(2):
        for k,cap in enumerate(CAPS):
            panel = trace[:,j,k].astype(int)
            ids = [RELEASES[j],RELEASES[j+1],cap]
            for m, name in enumerate(NAMES):
                ok,b,used = panel[:,m,:3].T
                out.append(fmt([*ids,name,ok.sum(),b.sum(),b.mean(),used.mean(),
                           np.sort(b)[math.ceil(.95*BLOCKS)-1],np.sort(b)[-math.ceil(.05*BLOCKS):].mean(),
                           b[ok==0].sum()]))
            for m in (0,2):
                gain = panel[:,1,0]-panel[:,m,0]
                save = panel[:,m,1]-panel[:,1,1]
                paired.append(fmt([*ids,NAMES[m],*ci(gain),*ci(save),(gain>0).sum(),(gain<0).sum(),
                               (save>0).sum(),(save<0).sum(),
                               ((save<0)&(panel[:,1,0]==0)&(panel[:,m,0]==0)).sum()]))
    return [(ROOT/'transfer.csv',table('ref new cap policy approved total_billed mean_billed mean_actual p95 top13_mean failed_bills'.split(),out)),
            (ROOT/'paired.csv',table('ref new cap control gain lo_gain hi_gain saved lo_saved hi_saved won lost cheaper dearer dearer_both_failed'.split(),paired))]


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--save', action='store_true')
    args = cli.parse_args()
    LOCAL, POOL = threshold(TAU, A/K), threshold(EPS, A)
    trace = sample(population())
    for path, data in tables(trace):
        if args.save:
            path.write_text(data)
        assert data == path.read_text()
        print(data)
    path = ROOT/'transfer.npz'
    if args.save:
        np.savez_compressed(path, trace=trace)
    with np.load(path) as ref:
        assert np.array_equal(ref['trace'], trace)
    print('Verified 4,608 method runs and paired summaries across both CPython transitions.')

