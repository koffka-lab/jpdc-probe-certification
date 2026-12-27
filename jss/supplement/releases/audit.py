"""Independent CPU checks of the versioned release records.

Run python3 audit.py, or supply --dir for another full set of records.
Use --all to check 256 rather than 16 blocks. NumPy and SciPy are needed.
The timestamps are integer seconds from the start of March in the input.
This program neither imports the policy implementation nor executes SQL.
"""
import argparse
from functools import lru_cache
from math import log, log1p
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from scipy.special import betaln

W = (0.6, 0.3, 0.1)
LOCAL, GLOBAL = 0.25, 0.15
TOL = 1e-12
H, CAP = 16, 48
ARMS = range(3)


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def query_masks(table, requests):
    """Compare each request with all table rows. No index or sorting."""
    p, d, col, fare, total, distance = table.T
    answers = np.zeros((3, len(requests)), dtype=np.int64)
    counts = np.zeros_like(answers)
    for j, (t, _, color) in enumerate(requests[:, :3]):
        selected = ((p >= t-3600) & (p < t),
                    (d >= t-21600) & (d < t),
                    (p >= t-86400) & (p < t) & (col == color))
        for i, values in enumerate((fare, total, distance)):
            rows = values[selected[i]]
            counts[i, j] = len(rows)
            answers[i, j] = rows.sum(dtype=np.int64)
    return answers, counts


def observed_steps(counts, mask):
    # Additional empirical cross-check identified by inspecting these data.
    # This is NOT a general formula for SQLite's virtual machine.
    wide = np.array([(mask >> i) & 1 for i in ARMS])[:, None]
    overhead = np.array([19, 19, 21])[:, None] - wide
    return overhead + (5-wide)*counts + (counts == 0)


def populations(root):
    with np.load(root/'inputs.npz') as r:
        table = r['table'].astype(np.int64)
    check(table.shape == (6433, 6), 'input shape')
    day = table[:, 0] // 86400 + 1
    cal = table[(day >= 2) & (day <= 14)]
    test = table[(day >= 15) & (day <= 31)]
    check((len(cal), len(test)) == (2796, 3395), 'dates or request counts')
    _, cal_counts = query_masks(table, cal)
    answers, test_counts = query_masks(table, test)
    with np.load(root/'calibration.npz') as ref:
        steps = observed_steps(cal_counts, 7)
        check(np.array_equal(steps, ref['steps']), 'calibration work')
        check(not np.any(ref['wrong']), 'nonzero calibration error flags')
        cutoff = np.quantile(steps, .95, axis=1, method='inverted_cdf')
        check(np.array_equal(cutoff, ref['cutoff']), 'nearest-rank limits')
    with np.load(root/'census.npz') as ref:
        check(np.array_equal(answers, ref['answers']), 'reference answer discrepancy')
        check(not np.any(ref['wrong']), 'nonzero SQL answer error flags')
        work = ref['steps']
        check(work.shape == (32, 3, len(test)), 'census work shape')
        for j in range(32):
            check(np.array_equal(work[j], observed_steps(test_counts, j % 8)),
                  'work count discrepancy in build %d' % j)
    print('Direct sums matched %d archived reference answers. All SQL error flags zero.'
          % answers.size)
    print('Row-count identity matched %d calibration and %d evaluation work counts.'
          % (steps.size, work.size))
    print('Recomputed nearest-rank limits:', cutoff.tolist())
    return work[:8] > cutoff[None, :, None]


@lru_cache(None)
def upper(n, f):
    """Solve the beta likelihood-ratio boundary above the sample proportion."""
    if f == n:
        return 1.0
    level = betaln(f+.5, n-f+.5) - betaln(.5, .5) + log(.05 / 3)
    def equation(q):
        return level - (f*log(q) if f else 0.0) - (n-f)*log1p(-q)
    return brentq(equation, f/n, np.nextafter(1.0, 0.0), xtol=2e-15)


@lru_cache(None)
def triples(balance):
    # Any feasible shorter allocation can spend the rest in arbitrary
    # failure-free batches without increasing a retained upper endpoint.
    return np.asarray([(a, b, balance-a-b) for a in range(balance+1)
                        for b in range(balance-a+1)], dtype=int).T


def possible(n, f, u, balance, joint):
    curves = np.empty((3, balance+1), dtype=float)
    for i in ARMS:
        curves[i, 0] = u[i]
        for r in range(1, balance+1):
            curves[i, r] = min(curves[i, r-1], upper(n[i]+r*H, f[i]))
    if joint:
        # Enumerate every full-spend triple, directly imposing both gates.
        a, b, c = triples(balance)
        x, y, z = curves[0, a], curves[1, b], curves[2, c]
        return np.any((np.maximum(np.maximum(x, y), z) <= LOCAL+TOL) &
                      (W[0]*x + W[1]*y + W[2]*z <= GLOBAL+TOL))
    # Independently reserve each arm's minimum to clear its local test,
    # then allow each of the other arms the full residual separately.
    need = [next((j for j, y in enumerate(row) if y <= LOCAL+TOL), balance+1)
            for row in curves]
    residual = balance - sum(need)
    if residual < 0:
        return False
    required = 0
    for i in ARMS:
        others = sum(W[k]*curves[k, need[k]+residual] for k in ARMS if k != i)
        for r in range(need[i], need[i]+residual+1):
            if others + W[i]*curves[i, r] <= GLOBAL+TOL:
                required += r
                break
        else:
            return False
    return required <= balance


def replay(outcomes, joint):
    n = [0, 0, 0]
    f = [0, 0, 0]
    u = [1., 1., 1.]
    for balance in range(CAP, -1, -1):
        unresolved = [i for i in ARMS if u[i] > LOCAL]
        approved = not unresolved and sum(W[i]*u[i] for i in ARMS) <= GLOBAL
        if approved or not balance or not possible(n, f, u, balance, joint):
            return [sum(n), int(approved), *n]
        if unresolved:
            k = max(unresolved, key=lambda i: u[i])
        else:
            k = max(ARMS, key=lambda i: W[i]*max(0, u[i]-f[i]/n[i])/(n[i]//H))
        f[k] += int(outcomes[k, n[k]:n[k]+H].sum())
        n[k] += H
        u[k] = min(u[k], upper(n[k], f[k]))
    raise RuntimeError('replay exceeded the cap')


def audit(root, blocks):
    risk = populations(root)
    with np.load(root/'trace_48.npz') as r:
        trace = r['trace']
    check(trace.shape[:2] == (256, 32) and trace.shape[-1] == 5, 'trace axes')
    check(np.array_equal(trace[:, :, 1:3], np.tile(trace[:, :8, 1:3], (1, 4, 1, 1))),
          'identical work streams must yield identical observed paths across versions')
    tested = 0
    for block in range(blocks):
        index = np.random.default_rng(62026000+block).integers(
            3395, size=(3, 1536), dtype=np.int32)
        for mask in range(8):
            outcomes = np.take_along_axis(risk[mask], index, axis=1)
            for method in (1, 2):
                result = replay(outcomes, method == 2)
                stored = trace[block, mask, method].tolist()
                check(stored == result,
                      'block %d mask %d method %d. Stored %s. Reconstructed %s.'
                      % (block, mask, method, stored, result))
                tested += len(result)
    print('PASS. Matched %d trace fields across %d blocks, 8 masks and 2 screens.'
          % (tested, blocks))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--all', action='store_true', help='audit every primary block')
    args = parser.parse_args()
    audit(args.dir, 256 if args.all else 16)
