"""Recompute paired CPU stress trajectories and validate saved records."""
import argparse
import csv
import hashlib
import io
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from scipy.stats import beta

BASE = Path(__file__).resolve().parent
R = 4096
NAMES = ('Good', 'PoolLow', 'PoolHigh', 'LocalLow', 'LocalHigh', 'Bad')
P = [(0.025, .04, .08), (.14, .15, .20), (.14, .15, .22),
     (.03, .05, .249), (.03, .05, .251), (.18, .21, .32)]
SHARED = (.1464, .164, .2696)
LAWS = [(kind, name, p) for kind in ('iid', 'sticky') for name, p in zip(NAMES, P)]
LAWS += [('iid', 'IncidentControl', SHARED), ('incident', 'Incident', SHARED),
         ('carry', 'Bad', P[5]), ('carry', 'Good', P[0])]
POLICY = ('direct', 'switch')


def run():
    assert hashlib.sha256((BASE / 'PLAN.md').read_bytes()).hexdigest() == (
        'db0da224890816514ae374bd78cf282eb65ee15e65cbc198745f2442f580d918')
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / 'stress'
        subprocess.run(['g++', '-O3', '-std=c++17', '-Wall', '-Wextra', '-pedantic',
                        str(BASE / 'stress.cpp'), '-o', str(binary)], check=True)
        text = subprocess.check_output([str(binary)], text=True)
    return np.fromstring(text, sep=' ', dtype=np.int16).reshape(len(LAWS), R, 2, 4)


def frac(n):
    """Count, proportion and pointwise exact 95% binomial interval."""
    low = 0 if n == 0 else beta.ppf(.025, n, R+1-n)
    high = 1 if n == R else beta.ppf(.975, n+1, R-n)
    return [int(n), f'{n/R:.8f}', f'{low:.8f}', f'{high:.8f}']


def fmt(x):
    return f'{x.mean():.6f}'


def report(x):
    ok, calls, bill, mask = np.moveaxis(x, -1, 0)
    assert np.all((0 <= calls) & (calls <= 768)) and np.all(bill == ((calls+15)//16)*16)
    assert np.all((mask >= 0) & (mask < 16)) and np.all((ok == 0) | (ok == 1))
    assert np.all((ok != 0) | (calls % 16 == 0))
    table, pairs = io.StringIO(), io.StringIO()
    comp = csv.writer(table, lineterminator='\n')
    matched = csv.writer(pairs, lineterminator='\n')
    def cols(*keys):
        return [key+'_'+s for key in keys for s in ('n', 'rate', 'lo95', 'hi95')]
    comp.writerow(['family', 'profile', 'policy', 'R', 'pA', 'pB', 'pC', 'mu', 'unsafe',
                   'mean_calls', 'mean_bill', 'miss_A', 'miss_B', 'miss_C']
                  + cols('local_miss', 'pool_miss', 'joint_coverage', 'approve', 'unsafe_approve'))
    matched.writerow(['family', 'profile', 'baseline', 'alternative', 'R',
                      'delta_calls', 'delta_bill', 'se_delta_bill'] + cols('gain', 'loss'))
    def contrast(key, name, left, right, a, b):
        gain = (b[:, 0] > a[:, 0])
        loss = (b[:, 0] < a[:, 0])
        if left == 'direct' and key != 'incident':
            assert not loss.any()
            approved = (a[:, 0] == 1)
            assert np.all(a[approved, 1:3] >= b[approved, 1:3])
        costs = b[:, 1:3] - a[:, 1:3]
        matched.writerow([key, name, left, right, R, fmt(costs[:, 0]), fmt(costs[:, 1]),
                          f'{costs[:,1].std(ddof=1)/np.sqrt(R):.6f}']
                         + frac(gain.sum()) + frac(loss.sum()))
    for k, (family, name, p) in enumerate(LAWS):
        mu = np.dot(p, [.6, .3, .1])
        unsafe = (max(p) > .25 or mu > .15)
        for j, method in enumerate(POLICY):
            failures = mask[k, :, j]
            n = ok[k, :, j].sum()
            violation = sum(1 << i for i, risk in enumerate((*p, mu))
                            if risk > (.25 if i < 3 else .15))
            assert np.all((failures[ok[k, :, j] > 0] & violation) == violation)
            comp.writerow([family, name, method, R, *p, f'{mu:.6f}', int(unsafe),
                           fmt(calls[k, :, j]), fmt(bill[k, :, j])]
                          + [np.count_nonzero(failures & flag) for flag in (1, 2, 4)]
                          + frac(np.count_nonzero(failures & 7))
                          + frac(np.count_nonzero(failures & 8))
                          + frac(np.count_nonzero(failures == 0)) + frac(n)
                          + frac(n if unsafe else 0))
        contrast(family, name, 'direct', 'switch', x[k, :, 0], x[k, :, 1])
    for carry, reset in [(14, 5), (15, 0)]:
        for j, method in enumerate(POLICY):
            contrast(method, LAWS[carry][1], 'carry', 'reset', x[carry, :, j], x[reset, :, j])
    return {'summary.csv': table.getvalue(), 'paired.csv': pairs.getvalue()}


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    args = argparse.ArgumentParser()
    args.add_argument('--save', action='store_true', help='overwrite reference outputs')
    save = args.parse_args().save
    x = run()
    path = BASE / 'traces.npz'
    reports = report(x)
    if save:
        np.savez_compressed(path, traces=x)
        for name, contents in reports.items():
            (BASE / name).write_text(contents)
    with np.load(path, allow_pickle=False) as saved:
        np.testing.assert_array_equal(saved['traces'], x, strict=True)
    for name, contents in reports.items():
        assert (BASE / name).read_text() == contents, name
    print('CPU stress check passed for 16 laws, 4096 pairs each and both reports.')


if __name__ == '__main__':
    main()
