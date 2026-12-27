"""Independent hitting-time check of SWITCH.md. No controller code is used."""
from pathlib import Path
import argparse
from math import log, log1p
from functools import lru_cache
from scipy.optimize import brentq
import numpy as np
from scipy.special import gammaln

BATCH, N, BLOCKS, LAYOUTS = 16, 1536, 256, 8
INF = N+1                 # A hitting time beyond the largest allowed budget.
CAPS = (24, 48, 96)


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def cutoffs(num, den, alpha):
    """Maximum passing failures at each sample size. -1 means none can pass.

    The upper root lies at or below t if the sample proportion is below t
    and the log beta-mixture ratio at t is at least log(1/alpha). Compute
    this directly for every integer count on the upper-root side.
    """
    t = num/den
    n, f = np.nonzero(np.arange(N*num//den+1)[None, :]*den <
                      np.arange(N+1)[:, None]*num)
    margin = (gammaln(f+.5)+gammaln(n-f+.5)-gammaln(n+1)
              - log(np.pi) - f*log(t) - (n-f)*log(1-t) + log(alpha))
    check(np.min(np.abs(margin)) > 1e-9, 'boundary too close for threshold test')
    allowed = np.full(N+1, -1, dtype=int)
    passing = margin > 0
    np.maximum.at(allowed, n[passing], f[passing])
    check(np.array_equal(passing, f <= allowed[n]), 'failure ordering')
    return allowed


def first(test):
    """One-based count at the first true entry of the last axis."""
    return np.where(test.any(axis=-1), test.argmax(axis=-1)+1, INF)


@lru_cache(None)
def raw(n, f):
    """Independent upper root for the dispatch order after pool success."""
    if n == f:
        return 1.
    base = (gammaln(f+.5)+gammaln(n-f+.5)-gammaln(n+1)
            - log(np.pi) + log(.05/6))
    def margin(q):
        return base - (f*log(q) if f else 0.) - (n-f)*log1p(-q)
    return brentq(margin, f/n, np.nextafter(1., 0.), xtol=2e-15)


def targeted_counts(start, hits, failures, extra):
    """Recover the unscreened path by merging three nonincreasing lists.

    The priority of call n+1 on an action is the retained upper endpoint
    after n. A stable sort of the lists for actions A, B, C therefore gives
    the entire dispatch order, including index-based ties, without running
    an adaptive controller. Only failed budgets need this reconstruction.
    """
    pending = np.flatnonzero(start < hits)
    check(len(pending) > 0, 'no deficit on a claimed failure')
    if len(pending) == 1:
        chosen = np.full(extra, pending[0], dtype=int)
    else:
        scores, arms = [], []
        for j in pending:
            end = min(hits[j], start[j]+extra)
            seq = np.array([raw(n, int(f)) for n, f in enumerate(failures[j, :end])])
            scores.append(np.minimum.accumulate(seq)[start[j]:])
            arms.append(np.full(end-start[j], j, dtype=int))
        order = np.argsort(-np.concatenate(scores), kind='stable')
        chosen = np.concatenate(arms)[order[:extra]]
    check(len(chosen) == extra, 'insufficient unqualified calls')
    return start + np.cumsum(chosen[:, None] == np.arange(3), axis=0)[BATCH-1::BATCH]


def failed_paths(routed, bits, pooled_failures, L, P, direct, switch, local, pool):
    """Compute all failed bills and action counts independently of the traces.

    In this finite design the maximum passing failure count increases weakly
    with n (checked before use). Inversion thus gives the first optimistic
    crossing for any current failure count. A previously passed gate remains
    passed. Screen only at fully charged batch boundaries.
    """
    tape = np.vstack((np.zeros((1, 3), dtype=int), routed[BATCH-1::BATCH]))
    costs = np.arange(0, N+1, BATCH)
    past_pool = P[:, None] <= costs
    pooled = np.pad(pooled_failures[:, BATCH-1::BATCH], ((0, 0), (1, 0)))
    next_pool = np.where(past_pool, costs, BATCH*np.searchsorted(pool[::BATCH], pooled))
    usage = np.broadcast_to(tape, (LAYOUTS,)+tape.shape)
    shifted = usage.copy()
    fails = np.pad(np.cumsum(bits, axis=-1), ((0, 0), (0, 0), (1, 0)))
    # Prefixes are shared over caps. Generate up to the largest failed cap.
    for i in range(LAYOUTS):
        limit = max((cap*BATCH for cap in CAPS if cap*BATCH < switch[i]), default=0)
        if limit > P[i]:
            q = P[i]//BATCH
            shifted[i, q+1:limit//BATCH+1] = targeted_counts(
                tape[q], L[i], fails[i], limit-P[i])

    def requirements(path):
        f = np.take_along_axis(fails, path.transpose(0, 2, 1), 2).transpose(0, 2, 1)
        return np.where(path >= L[:, None, :], path, np.searchsorted(local, f))

    direct_need = requirements(usage)
    switch_need = requirements(shifted)
    # Before the first pool hit, optimistic routing may already pay some
    # local deficits. Thereafter no additional routed calls are required.
    through_hit = tape[np.minimum(next_pool, N)//BATCH]
    required = np.where(past_pool, switch_need.sum(axis=-1),
                        np.maximum(switch_need, through_hit).sum(axis=-1))
    required = np.maximum(required, next_pool)
    result = np.zeros((len(CAPS), LAYOUTS, 3, 4), dtype=int)
    for k, cap in enumerate(CAPS):
        fixed_stop = (next_pool > cap*BATCH) | (direct_need > tape[cap]).any(axis=-1)
        for method in range(3):
            failed = (switch if method else direct) > cap*BATCH
            if method == 1:
                stops = np.full(LAYOUTS, cap)
            else:
                impossible = fixed_stop if method == 0 else required > cap*BATCH
                stops = first(impossible[:, :cap+1])-1
                check(np.all(stops[failed] <= cap), 'missing failure endpoint')
            rows = np.flatnonzero(failed)
            path = shifted if method else usage
            result[k, rows, method, 0] = stops[rows]*BATCH
            result[k, rows, method, 1:] = path[rows, stops[rows]]
    return result


def paths(root):
    with np.load(root/'calibration.npz') as cal, np.load(root/'census.npz') as z:
        fail = ((z['steps'] > cal['cutoff'][None, :, None]) | (z['wrong'] != 0))
    check(np.array_equal(fail, np.tile(fail[:LAYOUTS], (4, 1, 1))),
          'engine versions differ in binary outcomes')
    local = cutoffs(1, 4, .05/6)
    pool = cutoffs(3, 20, .05/2)
    check(np.all(np.diff(local) >= 0) and np.all(np.diff(pool[::BATCH]) >= 0),
          'failure-count cutoff inversion requires monotone tables')
    failures = np.empty((len(CAPS), BLOCKS, LAYOUTS, 3, 4), dtype=int)
    direct = np.empty((BLOCKS, LAYOUTS), dtype=int)
    switch = np.empty_like(direct)
    direct_n = np.empty((BLOCKS, LAYOUTS, 3), dtype=int)
    switch_n = np.empty_like(direct_n)
    labels = np.arange(3)
    thresholds = np.cumsum([.6, .3, .1])
    thresholds /= thresholds[-1]
    for b in range(BLOCKS):
        rng = np.random.default_rng(62026000+b)
        positions = rng.integers(3395, size=(3, N), dtype=np.int32)
        routes = np.searchsorted(thresholds, rng.random(N), side='right')
        routed = np.cumsum(routes[:, None] == labels, axis=0)
        bits = fail[:LAYOUTS, labels[:, None], positions]
        # Local hitting times depend only on the three indexed streams.
        L = first(np.cumsum(bits, axis=2) <= local[None, None, 1:])
        # Find pooled crossing along the complete, unchanged routing tape.
        rank = routed[np.arange(N), routes] - 1
        routed_failures = np.cumsum(bits[:, routes, rank], axis=1)
        P = BATCH*first(routed_failures[:, BATCH-1::BATCH] <= pool[BATCH::BATCH])
        # Even after local successes, common-route sampling revisits arms.
        last = np.max(first(routed.T[None, :, :] >= L[:, :, None]), axis=1)
        direct[b] = np.maximum(P, last)
        # After P, targeting pays exactly once for each outstanding deficit.
        at_pool = routed[np.minimum(P, N)-1]
        switch_n[b] = np.maximum(at_pool, L)
        switch[b] = P + np.maximum(L-at_pool, 0).sum(axis=1)
        # Counts stop at the exact hit. Only billing rounds to a batch.
        direct_n[b] = routed[np.minimum(N, direct[b])-1]
        failures[:, b] = failed_paths(routed, bits, routed_failures, L, P, direct[b],
                                      switch[b], local, pool)
    return direct, switch, direct_n, switch_n, failures


def verify(root):
    direct, switch, direct_n, switch_n, failures = paths(root)
    check(np.all(switch[direct <= N] <= direct[direct <= N]),
          'switch takes more calls on a successful direct path')
    approvals = 0
    passes = 0
    for k, cap in enumerate(CAPS):
        with np.load(root/('switch_%d.npz' % cap)) as r:
            trace = r['trace'].astype(int)
        check(trace.shape == (BLOCKS, LAYOUTS, 3, 5), 'trace shape')
        check(np.all((trace[..., 0] % BATCH == 0) & (trace[..., 0] <= cap*BATCH)
                     & (trace[..., 0] >= 0)), 'billing outside budget')
        for m in range(3):
            calls = switch if m else direct
            counts = switch_n if m else direct_n
            approved = calls <= cap*BATCH
            billed = BATCH*((calls+BATCH-1)//BATCH)
            record = trace[:, :, m]
            check(np.array_equal(record[:, :, 1], approved),
                  'cap %d method %d approval mismatch' % (cap, m))
            check(np.array_equal(record[:, :, 0][approved], billed[approved]),
                  'cap %d method %d passing cost mismatch' % (cap, m))
            check(np.array_equal(record[:, :, 2:].sum(-1)[approved], calls[approved]),
                  'cap %d method %d did not stop at the first joint pass' % (cap, m))
            check(np.array_equal(record[:, :, 2:][approved], counts[approved]),
                  'cap %d method %d passing counts mismatch' % (cap, m))
            actual = record[~approved][:, [0, 2, 3, 4]]
            expected = failures[k, :, :, m][~approved]
            check(np.array_equal(actual, expected),
                  'cap %d method %d failed bill or count mismatch' % (cap, m))
            approvals += approved.size
            passes += int(approved.sum())
        print('Cap %d. Direct %d, switch %d.' %
              (cap, (direct <= cap*BATCH).sum(), (switch <= cap*BATCH).sum()))
    print('PASS. Matched %d decisions, bills and endpoint count triples on '
          '%d successful and %d failed method runs (%d fields total).'
          % (approvals, passes, approvals-passes, 5*approvals))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dir', type=Path, default=Path(__file__).resolve().parent)
    verify(ap.parse_args().dir)
