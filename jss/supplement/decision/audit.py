"""Independent decision replay. Reuse input tapes alone from queues.py.

The default checks all accounting and replays blocks 0, 127 and 255 in
both applications. --all also verifies every dispatch and every screen.
"""
import argparse
import csv
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import betaln
from scipy.stats import t as student

from queues import inputs

BASE = Path(__file__).resolve().parent
BUDGETS = (3072, 6144, 12288)
METHODS = ('direct', 'switch', 'pilot', 'interleave', 'price')
LIMIT = 1536
BATCH = 16
CENTRAL = [math.comb(2*k, k) for k in range(LIMIT+1)]


def first_sizes(p, q, inverse_error, step):
    """Invert the mixture test exactly at p/q, without computing its roots.

    B(f+1/2,g+1/2)/pi = C(2f,f) C(2g,g) / [4^n C(n,f)].
    The ratio at p/q decreases with failures below the sample-mean
    boundary. Verify retention of the previous maximal passing count.
    """
    answer = [LIMIT+1]*(LIMIT+1)
    f = 0
    for n in range(step, LIMIT+1, step):
        def passing(k):
            a = CENTRAL[k]*CENTRAL[n-k]*q**n
            b = 4**n * math.comb(n, k)*p**k*(q-p)**(n-k)*inverse_error
            assert a != b
            return a > b
        assert f == 0 or passing(f-1)
        while f*q < n*p and passing(f):
            answer[f] = n
            f += 1
    return answer


LOCAL = first_sizes(1, 4, 120, 1)
POOL = first_sizes(3, 20, 40, 16)


@lru_cache(None)
def raw(n, f):
    """Root finding is needed only to rank competing upper bounds."""
    if n == f:
        return 1.
    a = betaln(f+.5, n-f+.5)-math.log(120*math.pi)
    def test(x):
        return a - (f*math.log(x) if f else 0.) - (n-f)*math.log1p(-x)
    return brentq(test, f/n, math.nextafter(1., 0.), xtol=1.e-15)


def oracle(bits, route, scheduled=True):
    """Return a replay function shared by all budgets for one proposal."""
    tape = route.tolist()
    counts = np.vstack(([0, 0, 0], np.cumsum(route[:, None] == np.arange(3), axis=0))).tolist() if scheduled else None
    cumulative = np.pad(np.cumsum(bits, axis=1), ((0, 0), (1, 0))).tolist()
    hit = [next((i for i, f in enumerate(row) if i >= LOCAL[f]), LIMIT+1)
           for row in cumulative]
    priority = [[1.] for _ in range(3)]

    def rank(i, k):
        row = priority[i]
        while len(row) <= k:
            n = len(row)
            row.append(min(row[-1], raw(n, cumulative[i][n])))
        return row[k]

    @lru_cache(None)
    def replay(method, cap):
        n = [0, 0, 0]
        passed = False
        pooled = fails = used = before = 0
        for start in range(0, cap, BATCH):
            need = []
            for j, k in enumerate(n):
                first = LOCAL[cumulative[j][k]]
                need.append(0 if k >= hit[j] else first-k if first <= LIMIT else LIMIT+1)
            left = cap-start
            prefix = 0 if passed else POOL[fails]-pooled
            if prefix > left:
                break
            if scheduled:
                end = left if method == 0 else prefix
                supply = [b-a for a, b in zip(counts[used], counts[used+end])]
                if sum(max(d, x) for d, x in zip(need, supply)) > left:
                    break
            elif sum(need)>left:  # the prefix comparison is already complete
                break

            # While local gates remain unresolved, interleaving follows
            # a three-batch cycle. A retained local pass is irreversible.
            def largest():
                return max(range(3), key=lambda i: rank(i, n[i]))
            target = None
            if not passed and method == 2 and start < 48:
                target = start//BATCH
            elif not passed and method >= 3 and start % 48 == 32 and any(need):
                target = largest() if method == 3 else max(range(3), key=lambda i: need[i]/2**i)
            if target is not None:
                before += BATCH
            for _ in range(BATCH):
                if passed and method > 0:
                    j = largest()
                elif target is not None:
                    j = target
                else:
                    j = tape[used]
                    used += 1
                    if not passed:
                        pooled += 1
                        fails += cumulative[j][n[j]+1]-cumulative[j][n[j]]
                        passed = pooled % BATCH == 0 and pooled >= POOL[fails]
                n[j] += 1
                if passed and n[0] >= hit[0] and n[1] >= hit[1] and n[2] >= hit[2]:
                    return (cap, start+BATCH, 1, *n, pooled, before)
        return (cap, sum(n), 0, *n, pooled, before)

    return replay


def risks(case):
    if case == 'sql':
        root = BASE.parent/'releases'
        with np.load(root/'calibration.npz') as cuts, np.load(root/'census.npz') as rows:
            failures = ((rows['steps'][:8] > cuts['cutoff'][None, :, None]) |
                        (rows['wrong'][:8] != 0))
    else:
        with np.load(BASE/'profiles.npz') as rows:
            failures = rows['fail'].astype(bool)
    total = failures.shape[2]
    f = failures.sum(2)
    return (f.max(1)*4 <= total) & ((6*f[:, 0]+3*f[:, 1]+f[:, 2])*2 <= 3*total)


def accounting(x):
    assert x.shape == (3, 256, 5, 16, 8) and np.all(x >= 0)
    cap, bill, ok, a, b, c, pooled, before = np.moveaxis(x, -1, 0)
    left = np.asarray(BUDGETS)[:, None, None, None] - bill.cumsum(-1)
    assert np.all(left >= 0) and np.array_equal(cap, np.minimum(768, left+bill))
    assert np.all(ok <= 1) and np.all(bill <= cap)
    calls = a+b+c
    assert np.array_equal(bill, ((calls+15)//16)*16)
    assert not np.any((calls < bill) & (ok == 0))
    assert np.all((pooled % 16 == 0) & (before % 16 == 0) & (pooled+before <= calls))
    assert np.all(before[:, :, :2] == 0)
    assert np.array_equal(before[:, :, 2], np.minimum(calls[:, :, 2], 48))
    assert np.all(before[:, :, 3:] <= pooled[:, :, 3:]//32*16)
    assert np.all(pooled[ok == 1] >= POOL[0])
    assert np.all(np.minimum(np.minimum(a, b), c)[ok == 1] >= LOCAL[0])
    # A direct success only transfers if the switch still has sufficient credit.
    covered = (ok[:, :, 0] > 0) & (cap[:, :, 1] >= bill[:, :, 0])
    assert np.all(ok[:, :, 1][covered] == 1)
    assert np.all(calls[:, :, 1][covered] <= calls[:, :, 0][covered])


def verify_reports(case, ids, x):
    """Rebuild reported means, paired intervals and contrast signs."""
    truth = risks(case)[ids]
    rows = {}
    for b, budget in enumerate(BUDGETS):
        direct = x[b, :, 0, :, 2].astype(bool) & truth
        for m, name in enumerate(METHODS):
            _, charges, passed, a, c2, c3, _, target = np.moveaxis(x[b, :, m], -1, 0)
            approved = passed.astype(bool)
            valid = approved & truth
            bad = approved & ~truth
            spend = charges.sum(1)
            count = valid.sum(1)
            v = dict(qualified=count, unsafe=bad.sum(1), billed=spend,
                     failed=((charges > 0) & ~approved).sum(1),
                     failed_bill=spend-(charges*approved).sum(1),
                     skipped=(charges == 0).sum(1), missed=truth.sum(1)-count,
                     gained=(valid & ~direct).sum(1), lost=(direct & ~valid).sum(1),
                     actual=(a+c2+c3).sum(1), weighted=(a+2*c2+4*c3).sum(1),
                     pretarget=target.sum(1), unused=budget-spend)
            for price in (500, 1500, 3000):
                v['net_'+str(price)] = count*price-spend
            rows[budget, name] = v
    with (BASE/(case+'_summary.csv')).open() as file:
        remaining = set(rows)
        for r in csv.DictReader(file):
            assert r['case'] == case
            key = (int(r['budget']), r['method'])
            remaining.remove(key)
            data = rows[key]
            for k, vec in data.items():
                assert math.isclose(float(r[k]), vec.mean(), abs_tol=1e-9), (case, key, k)
            q = data['qualified'].sum()
            if q:
                assert math.isclose(float(r['per_approval']), data['billed'].sum()/q)
            else:
                assert r['per_approval'] in ('', 'nan')
            assert int(r['unsafe_total']) == data['unsafe'].sum()
        assert not remaining
    keys = ('qualified', 'billed', 'weighted', 'net_500', 'net_1500', 'net_3000')
    expected = {(b, name, base, metric) for b, name in rows for base in METHODS[:2]
                if base != name for metric in keys}
    critical = student.ppf(.975, 255)
    with (BASE/(case+'_paired.csv')).open() as file:
        for r in csv.DictReader(file):
            assert r['case'] == case
            b, name, base, k = int(r['budget']), r['method'], r['base'], r['metric']
            expected.remove((b, name, base, k))
            d = rows[b, name][k]-rows[b, base][k]
            mean = d.sum()/256
            half = critical*math.sqrt(np.dot(d-mean, d-mean)/(255*256))
            np.testing.assert_allclose([float(r[j]) for j in ('gain', 'low', 'high')],
                                       [mean, mean-half, mean+half], rtol=1e-10, atol=1e-9)
            assert (d > 0).sum() == int(r['positive'])
            assert (d < 0).sum() == int(r['negative'])
        assert not expected


def audit(case, blocks):
    with np.load(BASE/(case+'.npz'), allow_pickle=False) as z:
        assert tuple(z['methods']) == METHODS and tuple(z['budgets']) == BUDGETS
        ids = z['ids'].astype(int)
        x = z['trace'].astype(int)
    assert ids.shape == (256, 16)
    if case == 'sql':
        assert np.all(np.sort(ids.reshape(-1, 8), axis=1) == np.arange(8))
    else:
        assert np.all((ids >= 0) & (ids < 192))
    accounting(x)
    verify_reports(case, ids, x)
    for b in blocks:
        proposals, observations, routes = inputs(case, b)
        np.testing.assert_array_equal(proposals, ids[b])
        for position in range(16):
            decide = oracle(observations[position], routes[position])
            for m in range(5):
                for budget_index in range(3):
                    row = x[budget_index, b, m, position]
                    answer = decide(m, int(row[0]))
                    if tuple(row) != answer:
                        raise AssertionError((case, b, position, m, budget_index, row, answer))
    print(f'{case} verified all 61440 accounting records, both reports and '
          f'{len(blocks)*16*5*3} independent replays.', flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    ap = argparse.ArgumentParser()
    ap.add_argument('--all', action='store_true', help='replay every controller decision')
    blocks = range(256) if ap.parse_args().all else (0, 127, 255)
    for sample in ('sql', 'webp'):
        audit(sample, blocks)

