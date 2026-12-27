"""Two-endpoint finite-horizon comparisons, run using python -B study.py."""
import csv
import hashlib
import sys
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from math import factorial
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DESIGNS = dict(I=(50, 5, 10), II=(75, 1, 20), III=(75, 2, 30),
               IV=(50, 15, 15), V=(25, 2, 20))  # percentages
CAPS = (16, 20, 26, 28)
START = ((32, 0), (16, 0), (16, 0))  # pool, A, B. None records a pass
DEN = 10000
UNIT = [DEN**r for r in range(max(CAPS) + 1)]
REWARD = 100
GATES = ((F(3, 20), F(1, 40)), (F(1, 4), F(1, 80)))
CONTROLS = ('direct', 'switch', 'pilot', 'alternate')


@lru_cache(None)
def crossed(pool, n, f):
    q, a = GATES[0 if pool else 1]
    s = n - f
    mixture = F(factorial(2*f)*factorial(2*s),
                4**n * factorial(f) * factorial(s) * factorial(n))
    return f < n*q and mixture*a >= q**f * (1-q)**s


def verify_gates():
    # Independent sequential Jeffreys predictive recursion. Permutation of
    # outcomes leaves the integrated likelihood at fixed (n,f) invariant.
    for pool in (True, False):
        q, a = GATES[0 if pool else 1]
        for f in range(62):
            evidence = a
            for n in range(1, 62):
                if n <= f:
                    evidence *= F(2*n-1, 2*n)/q
                else:
                    evidence *= F(2*(n-f)-1, 2*n)/(1-q)
                if n >= f:
                    assert crossed(pool, n, f) == (f < n*q and evidence >= 1)
    first = [next(n for n in range(f+1, 62) if crossed(pool, n, f))
             for pool in (True, False) for f in (0, 1)]
    assert first == [38, 58, 23, 35], first
    assert all(not crossed(True, n, 0) for n in range(1, 33))
    assert all(not crossed(False, n, 0) for n in range(1, 17))


@lru_cache(None)
def step(clock, failure, spacing=0):
    if clock is None:
        return None
    n, f = clock
    n, f = n+1, f+failure
    if n % (spacing or 1) == 0 and crossed(bool(spacing), n, f):
        return None
    return (n, f)


@lru_cache(None)
def need(clock, spacing=0):
    # Starting from an unpassed clock, find the earliest future pass with
    # no new failures. Larger values are irrelevant beyond the maximum cap.
    if clock is None:
        return 0
    for k in range(1, max(CAPS)+1):
        clock = step(clock, 0, spacing)
        if clock is None:
            return k
    return max(CAPS)+1


def minimum(state, h):
    pool, a, b = state
    return max(need(pool, h), need(a) + need(b))


def transition(state, h, action, law):
    w, pa, pb = law
    for i, weight, p in ((1, w, pa), (2, 100-w, pb)):
        if action != 'P' and action != ' AB'[i]:
            continue
        for y in (0, 1):
            prob = (weight if action == 'P' else 100)*(p if y else 100-p)
            child = list(state)
            child[i] = step(state[i], y)
            if action == 'P':
                child[0] = step(state[0], y, h)
            yield prob, tuple(child)


def optimal(h, law, flexible, net):
    # Value pair numerator over 10000**r. No rounding or tolerances.
    decisions = {}
    @lru_cache(None)
    def solve(state, r):
        need_min = minimum(state, h)
        if need_min == 0:
            return UNIT[r], 0
        if need_min > r:
            return 0, 0
        best = (0, 0)
        key = (0, 0)
        decisions[state, r] = 'stop'
        for action in ('PAB' if flexible or state[0] is None else 'P'):
            # A test directed to an already passed label leaves all clocks
            # unchanged and loses one call. Such an action is dominated.
            if action != 'P' and state[' AB'.index(action)] is None:
                continue
            success, cost = 0, UNIT[r]
            for weight, child in transition(state, h, action, law):
                child_q, child_c = solve(child, r-1)
                success += weight*child_q
                cost += weight*child_c
            score = (REWARD*success-cost, success) if net else (success, -cost)
            if score > key:
                best = success, cost
                key = score
                decisions[state, r] = action
        return best
    return solve, decisions


def control(name, state, t):
    pool, a, b = state
    if name == 'pilotA' and t == 0:
        return 'A'
    if name == 'direct':
        return 'P'
    if pool is None:
        return 'A' if need(a) >= need(b) else 'B'
    if b is not None and ((name == 'pilot' and t == 0)
                          or (name == 'alternate' and t % 2 == 0)):
        return 'B'
    return 'P'


def forward(h, law, cap, name, decisions=None, initial=START):
    # Forward mass balance, with an independent event enumeration in Fraction
    # units. Directed actions have no pooled update even if h would divide n+1.
    w, pa, pb = (F(x, 100) for x in law)
    current = {initial: F(1)}
    q = cost = abandoned = F(0)
    pre = F(0)
    first = None
    for t in range(cap+1):
        following = defaultdict(F)
        for state, mass in current.items():
            if all(x is None for x in state):
                q += mass
                continue
            r = cap-t
            if minimum(state, h) > r:
                abandoned += mass
                continue
            action = (decisions[state, r] if decisions is not None
                      else control(name, state, t))
            if t == 0:
                first = action
            if action == 'stop':
                abandoned += mass
                continue
            assert r > 0 and action in ('P', 'A', 'B')
            cost += mass
            if state[0] is not None and action != 'P':
                assert not name.startswith('prefix')
                pre += mass
            a_prob = w if action == 'P' else int(action == 'A')
            for i, route, p in [(1, a_prob, pa), (2, 1-a_prob, pb)]:
                if route:
                    for y, chance in enumerate((1-p, p)):
                        child = list(state)
                        for j in ([0, i] if action == 'P' else [i]):
                            if state[j] is not None:
                                n, f = state[j]
                                n, f = n+1, f+y
                                check = j != 0 or n % h == 0
                                passed = check and crossed(j == 0, n, f)
                                child[j] = None if passed else (n, f)
                        following[tuple(child)] += mass*route*chance
        current = following
    assert not current and q+abandoned == 1 and 0 <= pre <= cost <= cap
    return q, cost, pre, first or 'stop'


def collect():
    rows = []
    for (case, law), h in product(DESIGNS.items(), (1, 16)):
        solvers = {}
        for flexible, net in product([False, True], repeat=2):
            key = ('free' if flexible else 'prefix') + ('_net' if net else '_power')
            solvers[key] = optimal(h, law, flexible, net)
        for cap in CAPS:
            vals = {}
            for name in (*CONTROLS, *solvers):
                if name in solvers:
                    solve, decisions = solvers[name]
                    q0, c0 = solve(START, cap)
                    q, c, pre, first = forward(h, law, cap, name, decisions)
                    assert (q*UNIT[cap], c*UNIT[cap]) == (q0, c0)
                else:
                    q, c, pre, first = forward(h, law, cap, name)
                value = REWARD*q-c
                vals[name] = q, value
                rows.append(dict(case=case, h=h, cap=cap, policy=name,
                                 first=first, qualify=f'{float(q):.10f}',
                                 calls=f'{float(c):.10f}', net=f'{float(value):.10f}',
                                 pre_calls=f'{float(pre):.10f}',
                                 exact_qualify=str(q), exact_calls=str(c),
                                 exact_net=str(value), exact_pre_calls=str(pre)))
            for i, metric in enumerate(('power', 'net')):
                assert vals['free_'+metric][i] == max(v[i] for v in vals.values())
                assert vals['prefix_'+metric][i] == max(
                    vals[policy][i] for policy in ('direct','switch','prefix_power','prefix_net'))
            assert vals['switch'][0] >= vals['direct'][0]
        for solve, decisions in solvers.values():
            solve.cache_clear()
            decisions.clear()
        print('checked', case, h, flush=True)
    return rows


def gaps(rows):
    table = defaultdict(dict)
    for r in rows:
        table[r['case'],r['h'],r['cap']][r['policy']] = r
    out = []
    for (case, h, cap), d in table.items():
        record = dict(case=case,h=h,cap=cap)
        for metric, col in [('power','exact_qualify'), ('net','exact_net')]:
            free = F(d['free_'+metric][col])
            prefix = F(d['prefix_'+metric][col])
            diff = free-prefix
            record[metric+'_gain'] = f'{float(diff):.10f}'
            record[metric+'_strict'] = int(diff>0)
            record[metric+'_first'] = d['free_'+metric]['first']
            record[metric+'_gap_switch'] = f"{float(free-F(d['switch'][col])):.10f}"
        out.append(record)
    return out


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Checks require assertions. Omit -O.')
    plan = hashlib.sha256((ROOT/'PLAN.md').read_bytes()).hexdigest()
    assert plan == (ROOT/'PLAN.sha256').read_text().split()[0]
    verify_gates()
    rows = collect()
    for file, data in [('values.csv', rows), ('gaps.csv', gaps(rows))]:
        path = ROOT/file
        if '--check' in sys.argv:
            with path.open(newline='') as f:
                expected = list(csv.DictReader(f))
            assert expected == [{k: str(v) for k,v in d.items()} for d in data], file
        else:
            with path.open('w',newline='') as f:
                writer = csv.DictWriter(f, fieldnames=data[0], lineterminator='\n')
                writer.writeheader()
                writer.writerows(data)
    print('Verified', len(rows), 'policy values across',len(rows)//8,'design cells.')
