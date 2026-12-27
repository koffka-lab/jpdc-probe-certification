#!/usr/bin/env python3
"""Independent CPU replication of the single prospective primary comparison.

Run with Python, SciPy and NumPy. No compiled simulation library or saved
endpoints are used. Only after replaying every seeded request do we open the
archived arrays for comparison. Recreates results/primary_audit.json on success.
"""
from functools import lru_cache
from itertools import accumulate
from pathlib import Path
from decimal import Decimal, localcontext
from math import fsum, log, log1p, sqrt
import json
import numpy as np
from scipy.optimize import brentq
from scipy.special import betaln
from scipy.stats import t as student

OUTPUT = Path(__file__).resolve().parent / 'results'
FIRST, N, JOBS = 31415900, 300, 12
S, CAP, SHARED = 16, 40, 240  # one budget unit is 16 tokens
LIMIT, ERROR_RATE = .20, .05
RANGES = ((.005, .045), (.08, .17), (.21, .35))
LABELS = ('budget', 'joint')


def require(test, what):
    if not test:
        raise ValueError(what)


def requests(seed):
    """Regenerate raw PCG64 outcomes including RNG advances for other studies."""
    rand = np.random.Generator(np.random.PCG64(seed))
    for k in rand.permutation([2, 3, 5] * 4).tolist():
        regime = int(rand.integers(0, 3))
        nominal = rand.uniform(*RANGES[regime])
        risk = np.clip(nominal + rand.uniform(-.025, .025, k), .001, 1.)
        weights = np.array(list(range(k, 0, -1))) / (k * (k + 1) / 2)
        prices = tuple(1 + j % 3 for j in range(k))
        raw = rand.random((k, 80*S)) < risk[:, None]
        # The original generator also creates a warm start and pooled action
        # schedule before advancing to the next request, on the same stream.
        rand.binomial(S, risk)
        rand.choice(k, size=80*S, p=weights)
        pars = [k, regime, fsum(weights*risk), S*sum(prices), *risk, *([-1.]*(5-k))]
        yield pars, raw, tuple(weights.tolist()), prices


@lru_cache(None)
def sequence(prices):
    """Largest cumulative deficit, first action wins ties. High precision
    avoids round-off ties in the double precision scheduling code."""
    with localcontext() as ctx:
        ctx.prec = 55
        k = len(prices)
        targets = [(Decimal(k-i)/c).sqrt() for i, c in enumerate(prices)]
        total = sum(targets)
        counts = [0]*k
        order = []
        for step in range(1, CAP+1):
            # Scaling all deficits by the same positive constant is immaterial.
            j = max(range(k), key=lambda i: step*targets[i] - total*counts[i])
            counts[j] += 1
            order.append(j)
        return tuple(order)


@lru_cache(None)
def upper(k, batches, failures):
    """Root on the upper likelihood branch via log-beta and Brent's method."""
    n = S*batches
    if failures == n:
        return 1.0
    f, g = failures, n-failures
    threshold = float(betaln(f+.5, g+.5) - betaln(.5, .5)) + log(ERROR_RATE/k)
    if f == 0:
        return -np.expm1(threshold/n)
    def score(p):
        return f*log(p) + g*log1p(-p) - threshold
    # A root closer to 1 than the final floating-point number rounds to 1.
    end = float(np.nextafter(1., 0.))
    if score(end) >= 0:
        return 1.
    return brentq(score, f/n, end, xtol=1e-15, rtol=1e-15)


@lru_cache(None)
def curve(k, count, failures, current):
    """Apply the running minimum at every optimistic batch boundary."""
    path = (upper(k, n, failures) for n in range(count+1, CAP+1))
    return np.fromiter(accumulate(path, min, initial=current), dtype=float)


@lru_cache(None)
def allocations(prices, available):
    """Enumerate all full-spend vectors independently of any knapsack DP.

    Action 0 costs one unit, so any underspending vector can be extended by
    spending the residual there. Running minima ensure this cannot increase
    risk, hence the minimum over this list also covers underspending.
    """
    def build(j, residual):
        if j == 0:
            yield (residual,)
            return
        fee = prices[j]
        for num in range(residual//fee + 1):
            for rest in build(j-1, residual-num*fee):
                yield rest + (num,)
    return np.asarray(list(build(len(prices)-1, available)), dtype=np.intp).T.copy()


def can_pay(options, prices, budget, method):
    if method == 'joint':
        grid = allocations(prices, budget)
        # add weighted endpoints for every full-spend vector
        complete = sum(x[ns] for x, ns in zip(options, grid))
        return bool(complete.min() <= LIMIT)
    # Each other action separately gets the entire remaining budget.
    # Scan the focal action's counts linearly, then sum the required costs.
    best = [float(x[budget//c]) for x, c in zip(options, prices)]
    total = 0
    for i, (x, c) in enumerate(zip(options, prices)):
        outside = fsum(best[:i] + best[i+1:])
        for n in range(budget//c + 1):
            if x[n] + outside <= LIMIT:
                total += n*c
                break
        else:
            return False
    return total <= budget


def replay(raw, weights, prices, allowance, method):
    """Online path at the actual request allowance, without a table of caps."""
    k = len(prices)
    spent = 0
    done, bad, high = [0]*k, [0]*k, [1.]*k
    qualified = False
    for action in sequence(prices):
        left = allowance - spent
        if prices[action] > left:
            break
        options = [w*curve(k, n, f, u) for w,n,f,u in zip(weights,done,bad,high)]
        if not can_pay(options, prices, left, method):
            break
        at = S*done[action]
        bad[action] += int(raw[action, at:at+S].sum())
        done[action] += 1
        spent += prices[action]
        high[action] = min(high[action], upper(k, done[action], bad[action]))
        qualified = fsum(w*x for w,x in zip(weights, high)) <= LIMIT
        if qualified:
            break
    return (spent*S, sum(done), int(qualified), allowance*S)


def regenerate():
    paths = np.empty((N, 2, JOBS, 4), dtype=np.int64)
    params = np.empty((N, JOBS, 9), dtype=float)
    for b in range(N):
        balance = [SHARED]*2
        for i, (p, obs, w, c) in enumerate(requests(FIRST+b)):
            params[b, i] = p
            for m, method in enumerate(LABELS):
                record = replay(obs, w, c, min(balance[m], CAP), method)
                paths[b, m, i] = record
                balance[m] -= record[0]//S
                require(balance[m] >= 0, 'overspent block')
    return params, paths


def main():
    params, paths = regenerate()
    with np.load(OUTPUT/'blocks.npz', allow_pickle=False) as saved:
        max_error = float(np.abs(params - saved['parameters']).max())
        require(max_error < 5e-15, f'parameters differ by {max_error}')
        cap = saved['caps'].tolist().index(CAP)
        share = saved['shares'].tolist().index(.50)
        indices = [saved['names'].tolist().index(m) for m in LABELS]
        archived = np.take(saved['trace'][:, 0, cap, share], indices, axis=1)
    mismatches = np.argwhere(paths != archived)
    if mismatches.size:
        b,m,i,h = mismatches[0]
        raise AssertionError(f'{len(mismatches)} discrepancies, first block={b}, '
                             f'method={LABELS[m]}, request={i}, field={h}, '
                             f'audit={paths[b,m,i]}, archive={archived[b,m,i]}')
    certs = paths[..., 2].sum(axis=2)
    delta = certs[:, 1]-certs[:, 0]
    avg, sd = float(delta.mean()), float(delta.std(ddof=1))
    hw = float(student.ppf(.975, N-1))*sd/sqrt(N)
    record = {
        'scope': 'Cold start, 40 cheapest batches per request, 50% shared budget',
        'calculation': 'Seed replay, independent beta roots, full-spend enumeration, direct marginal search',
        'comparison': 'joint minus budget-aware marginal',
        'unit': 'qualifications per block of 12 requests',
        'first_seed': FIRST, 'last_seed': FIRST+N-1, 'independent_blocks': N,
        'requests': N*JOBS, 'max_absolute_parameter_difference': max_error,
        'fields': ['tokens_spent', 'batches_tested', 'qualified', 'token_allowance'],
        'trace_values_checked': int(paths.size), 'trace_discrepancies': 0,
        'means': {label: float(certs[:, m].mean()) for m,label in enumerate(LABELS)},
        'mean_difference': avg, 'paired_sd': sd, 'paired_student_95': [avg-hw, avg+hw],
        'block_difference_counts': {str(v): int((delta==v).sum()) for v in np.unique(delta)},
        'scope_limit': 'Reuses PCG64 stream specification. Does not validate other arms, workloads or model assumptions.'
    }
    text = json.dumps(record, indent=2, allow_nan=False) + '\n'
    (OUTPUT/'primary_audit.json').write_text(text, encoding='utf-8')
    print(text, end='')


if __name__=='__main__':
    main()
