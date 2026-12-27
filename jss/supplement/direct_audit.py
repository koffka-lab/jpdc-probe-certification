#!/usr/bin/env python3
"""Independent direct-mixture and scheduled-pooled replay using NumPy and SciPy.

No simulator, stored roots or stop decisions enter the reconstruction. The
audit recomputes both policies with failure-count boundaries and suffix maxima.
It verifies the simulated primary setting and every measured software setting.
"""
import copy
from cases.unpack import unpack
unpack()
import csv
from functools import lru_cache
import json
from math import comb, fsum, log, log1p
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import betaln
from scipy.stats import t as student

BASE = Path(__file__).resolve().parent
R = BASE/'results'
MODES = ('direct', 'direct_order')
SERVICES = ('compression', 'retrieval')
SIZE, N, JOBS = 16, 300, 12
CAP, POT = 640, 3840


def check(ok, where):
    if not ok:
        raise ValueError(where)


@lru_cache(None)
def endpoint(n, f, inv_alpha):
    """Jeffreys mixture log-likelihood root above the empirical risk."""
    if f == n:
        return 1.
    g = n-f
    cut = float(betaln(f+.5, g+.5) - betaln(.5, .5)) - log(inv_alpha)
    if f == 0:
        return -np.expm1(cut/n)
    def log_gap(p):
        return f*log(p) + g*log1p(-p) - cut
    high = float(np.nextafter(1., 0.))
    if log_gap(high) >= 0.:
        return 1.
    return brentq(log_gap, f/n, high, xtol=1e-15, rtol=1e-15)


@lru_cache(None)
def central(f):
    return comb(2*f, f)


def exact_pass(n, f, tick, inv_alpha):
    """Cross-multiply the Jeffreys inequality at p=tick/20 on the upper side.

    The Jeffreys likelihood is C(2f,f) C(2g,g) / (4**n C(n,f)).
    """
    if 20*f >= tick*n:
        return False
    g = n-f
    return (5**n * central(f) * central(g) >=
            inv_alpha * comb(n, f) * tick**f * (20-tick)**g)


@lru_cache(None)
def cutoff(batch, tick, inv_alpha):
    """Largest permissible number of observed failures, or -1 if impossible."""
    n = SIZE*batch
    low, high = -1, n
    while high-low > 1:
        trial = (low+high)//2
        if endpoint(n, trial, inv_alpha) <= tick/20:
            low = trial
        else:
            high = trial
    # Certify both sides of every reachable threshold using integer arithmetic.
    check(low == -1 or exact_pass(n, low, tick, inv_alpha), ('low', n, low, tick))
    check(not exact_pass(n, high, tick, inv_alpha), ('high', n, high, tick))
    return low


def actions(rand, weights, size):
    """Compare inverse-CDF draws to the PCG64 choice convention."""
    twin = copy.deepcopy(rand)
    cdf = np.cumsum(weights)
    ids = np.searchsorted(cdf/cdf[-1], rand.random(size), side='right')
    check(np.array_equal(ids, twin.choice(len(weights), size=size, p=weights)),
          'categorical action stream')
    return ids


def prefixes(fees, failures):
    return (np.r_[0, np.cumsum(fees.reshape(-1, SIZE).sum(axis=1))],
            np.r_[0, np.cumsum(failures.reshape(-1, SIZE).sum(axis=1))])


def replay(costs, failures, cap, tick, inv_alpha):
    """Stop at the first pass. Screen when even zero additional failures
    cannot meet any future boundary on an affordable prefix of this schedule.
    Both policies are evaluated at this same cap before selecting one.
    """
    count = int(np.searchsorted(costs, cap, side='right'))-1
    check(costs[count] <= cap and
          (count+1 == len(costs) or costs[count+1] > cap), 'prefix overflow')
    limits = [cutoff(i, tick, inv_alpha) for i in range(1, count+1)]
    last_possible = [-1]*(count+1)
    for i in reversed(range(count)):
        last_possible[i] = max(limits[i], last_possible[i+1])
    stop = next(i for i in range(count+1) if failures[i] > last_possible[i])
    first = next((i for i,v in enumerate(limits, 1) if failures[i] <= v), None)
    if first is not None:
        check(first <= stop, 'screen loses an attainable pass')
        stop = first
    def record(i):
        return int(costs[i]), i, int(first is not None), cap
    return record(count if first is None else first), record(stop)


def portfolios():
    paths = np.empty((N, 2, JOBS, 4), dtype=np.int64)
    params = np.empty((N, JOBS, 9))
    n_actions = 80*SIZE
    ranges = ((.005,.045), (.08,.17), (.21,.35))
    for b in range(N):
        rng = np.random.Generator(np.random.PCG64(31415900+b))
        remaining = [POT, POT]
        for t, k in enumerate(rng.permutation([2,3,5]*4).tolist()):
            group = int(rng.integers(0, 3))
            risk = np.clip(rng.uniform(*ranges[group]) + rng.uniform(-.025, .025, k),
                           .001, 1.)
            weights = np.arange(k, 0, -1)/(k*(k+1)/2)
            tariffs = (np.arange(k) % 3) + 1
            params[b,t] = [k, group, fsum(weights*risk), SIZE*tariffs.sum(),
                           *risk, *([-1.]*(5-k))]
            by_action = rng.random((k, n_actions)) < risk[:,None]
            rng.binomial(SIZE, risk)  # unused prior before action selection
            ids = actions(rng, weights, n_actions)
            # Consume one trial from the chosen action, retaining its next
            # unseen index. No observation is reused within this request.
            tapes = [iter(row) for row in by_action]
            binary = np.fromiter((next(tapes[j]) for j in ids), int, n_actions)
            cost, fail = prefixes(tariffs[ids], binary)
            for m in range(2):
                row = replay(cost, fail, min(remaining[m], CAP), 4, 20)[m]
                paths[b, m, t] = row
                remaining[m] -= row[0]
                check(remaining[m] >= 0, ('block overspend', b, m))
    with np.load(R/'blocks.npz', allow_pickle=False) as ref:
        check(np.allclose(params, ref['parameters'], rtol=0, atol=5e-15),
              'simulated parameters')
        cap, share = ref['caps'].tolist().index(40), ref['shares'].tolist().index(.5)
        inds = [ref['names'].tolist().index(m) for m in MODES]
        archive = np.take(ref['trace'][:,0,cap,share], inds, axis=1)
    if not np.array_equal(paths, archive):
        b,m,j,h = np.argwhere(paths != archive)[0]
        raise ValueError((b, m, j, h, paths[b,m,j], archive[b,m,j]))
    certified = paths[:,:,:,2].sum(axis=2)
    delta = certified[:,1]-certified[:,0]
    hw = float(student.ppf(.975, N-1)*delta.std(ddof=1)/np.sqrt(N))
    mean = float(delta.mean())
    return {
        'setting': 'Cold start, 40 cheapest batches per request, 50% shared budget',
        'blocks': N, 'requests': N*JOBS, 'action_draws_checked': N*JOBS*n_actions,
        'fields': ['tokens_spent', 'batches_tested', 'qualified', 'token_allowance'],
        'trace_values_checked': int(paths.size), 'trace_discrepancies': 0,
        'mean_passes_per_block': {m: float(certified[:,i].mean()) for i,m in enumerate(MODES)},
        'mean_tokens_per_block': {m: float(paths[:,i,:,0].sum(axis=1).mean())
                                  for i,m in enumerate(MODES)},
        'secondary_direct_order_minus_direct': mean,
        'paired_student_95_descriptive': [mean-hw, mean+hw],
        'block_difference_counts': {str(d): int((delta==d).sum()) for d in np.unique(delta)}
    }


def read_table(path):
    with path.open(encoding='utf-8', newline='') as src:
        yield from csv.DictReader(src)


def compare_csv(filename, rebuilt, by_context):
    seen = set()
    for r in read_table(R/filename):
        if r['method'] not in MODES:
            continue
        key = (r['service'], float(r['epsilon']), int(r['allowance']), r['method'])
        if by_context:
            key += (int(r['context']),)
        check(key in rebuilt and key not in seen, ('unexpected row', key))
        actual = (int(r['calls']), int(r['pass_context' if by_context else 'qualified']))
        check(rebuilt[key] == actual, (filename, key, rebuilt[key], actual))
        seen.add(key)
    check(seen == set(rebuilt), ('absent rows', filename))


def software():
    data = {(s, c): np.full((4096,3), -1, int) for s in SERVICES for c in (0,1)}
    for r in read_table(BASE/'cases'/'observations.csv'):
        s, c = r['service'], int(r['context'])
        i, j = int(r['replicate']), int(r['action'])
        sample = data[s,c]
        check(0 <= i < 4096 and 0 <= j < 3 and sample[i,j] == -1, 'replicate index')
        value = int(r['value'])
        miss = value > 4096 if s == 'compression' else value < 9
        sample[i,j] = int(not int(r['valid']) or miss)
        check(sample[i,j] == int(r['failure']), 'inconsistent recorded functional outcome')
    per_context, per_service = {}, {}
    for (s,c), obs in data.items():
        check((obs >= 0).all(), 'incomplete measurements')
        rng = np.random.Generator(np.random.PCG64(78244+c+5*SERVICES.index(s)))
        ids = actions(rng, [.5,.3,.2], len(obs))
        # Paired CPU measurements use exactly one action per request index.
        y = np.choose(ids, obs.T)
        cost, fail = prefixes(np.ones(len(y), int), y)
        for tick in range(1,20):
            for cap in (96,384,1536,6144):
                rows = replay(cost, fail, cap//2, tick, 40)
                for m, (used, n, passed, _) in zip(MODES, rows):
                    check(used == SIZE*n, 'non-unit software price')
                    key = (s,tick/20,cap,m)
                    per_context[key+(c,)] = (used, passed)
                    old, both = per_service.get(key, (0,1))
                    per_service[key] = (old+used, int(both and passed))
    compare_csv('contexts.csv', per_context, True)
    compare_csv('services.csv', per_service, False)
    summary = {}
    for s in SERVICES:
        for m in MODES:
            cells = [v for k,v in per_service.items() if k[0] == s and k[3] == m]
            summary[s+'/'+m] = {'cells':len(cells), 'sum_calls':sum(v[0] for v in cells),
                                'passing_cells':sum(v[1] for v in cells)}
    return {'settings': len(per_service)//2, 'action_draws_checked': len(data)*4096,
            'functional_rows_checked':len(data)*4096*3,
            'context_rows':len(per_context), 'service_rows':len(per_service),
            'calls_and_pass_discrepancies':0, 'descriptive_grid_totals':summary}


def main():
    results = {'method':'Independent action draws by inverse CDF, SciPy beta roots, '
               'integer boundary checks and suffix maxima over affordable batches',
               'portfolios':portfolios(), 'software':software(),
               'distinct_failure_cutoffs_verified':cutoff.cache_info().currsize,
               'scope':'Replays the specified seeded schedules and recorded outcomes. '
                       'Grid settings reuse measurements. Raw simulation action IDs are '
                       'regenerated from seeds and checked against NumPy choice, not an archived action log.'}
    encoded = json.dumps(results, indent=2, allow_nan=False)+'\n'
    (R/'direct_audit.json').write_text(encoded, encoding='utf-8')
    print(encoded, end='')


if __name__ == '__main__':
    main()
