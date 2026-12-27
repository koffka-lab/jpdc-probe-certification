#!/usr/bin/env python3
"""Exact two-source benchmark. Python 3.9+ standard library; no random draws."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
from functools import lru_cache
from math import comb
from pathlib import Path
import csv

HERE = Path(__file__).resolve().parent
Q = 1 << 80            # endpoint enclosure lattice
DEN = 20               # denominator of the two Bernoulli risks
EPS100 = 35            # gate threshold in percent
R = 100                # reward for qualifying, in additional cost units
FIXED = ('none', 'zero_margin', 'budget_margin', 'joint', 'schedule')
METHODS = FIXED + ('fixed_oracle', 'oracle')

@dataclass(frozen=True)
class Design:
    name: str
    prior: tuple        # fixed initial observations; all had zero failures
    cost: tuple
    weight: tuple       # percentages summing to 100
    failures: tuple     # true Bernoulli probabilities, in units of 1/DEN
    caps: tuple

CASES = (
    Design('A', (6,6), (1,2), (50,50), (1,2), (22,28,36)),
    Design('B', (7,6), (2,3), (40,60), (3,1), (35,44,56)),
)


def upper(n, f):
    """Enclose the upper Jeffreys mixture endpoint in [q/Q,(q+1)/Q].

    At p=x/Q, compare p^f(1-p)^(n-f) to the Jeffreys marginal / 40
    using integers. Return Q for an upper endpoint of one.
    """
    if f == n:
        return Q
    g = n - f
    rhs = comb(2*f,f)*comb(2*g,g)*(Q**n)
    multiple = 40*(4**n)*comb(n,f)
    def inside(x):
        return multiple*(x**f)*((Q-x)**g) >= rhs
    lo, hi = (Q*f+n-1)//n, Q  # upper branch from the MLE to 1
    assert inside(lo) and not inside(hi)
    while hi - lo > 1:
        x = (lo+hi)//2
        if inside(x):
            lo = x
        else:
            hi = x
    assert inside(lo) and not inside(hi)
    return lo


def make_endpoints(N):
    U = [tuple(upper(n,f) for f in range(n+1)) for n in range(N+1)]
    # Verify the monotonicity used by the optimistic all-success bound.
    for row in U:
        assert all(x+1 < y for x,y in zip(row,row[1:]))
    return U


def decimal(n, d):
    with localcontext() as ctx:
        ctx.prec = 40
        return format(Decimal(n)/Decimal(d),'.10f')


def solve(case, cap, U, unpruned_check=False):
    c0,c1 = case.cost
    w0,w1 = case.weight
    assert w0 + w1 == 100
    prices = case.cost
    powers = tuple(DEN**b for b in range(cap+1))
    n0, n1 = case.prior
    def good(x, y):
        v = w0*x + w1*y
        if v > EPS100*Q:
            return False
        if v+100 <= EPS100*Q:
            return True
        raise ArithmeticError('Indeterminate interval at gate; increase endpoint precision.')

    def start(n):
        return (n, 0, min(U[j][0] for j in range(n+1)))

    def obs(s, fail):
        n,f,x = s
        return n+1, f+fail, min(x, U[n+1][f+fail])

    @lru_cache(None)
    def optimistic(s, count):
        n,f,x = s
        ans = [x]
        for k in range(1,count+1):
            x = min(x,U[n+k][f])
            ans.append(x)
        return tuple(ans)

    def possible(a, d, b, rule):
        if rule == 'none':
            return True
        if rule == 'schedule':
            # This reference order does not depend on observed failures.
            # Check the best possible path until no further action fits.
            while b >= min(prices):
                if fixed(a,d,b) == 0:
                    a = obs(a,0)
                    b -= c0
                else:
                    d = obs(d,0)
                    b -= c1
            return good(a[2],d[2])
        A = optimistic(a, b//c0)
        B = optimistic(d, b//c1)
        if rule == 'joint':
            return any(good(x, B[(b-i*c0)//c1]) for i,x in enumerate(A))
        x,y = (0,0) if rule == 'zero_margin' else (A[-1],B[-1])
        i = next((i for i,u in enumerate(A) if good(u,y)),len(A))
        j = next((j for j,u in enumerate(B) if good(x,u)),len(B))
        return i*c0 + j*c1 <= b

    def fixed(a,d,b):
        # Equalize n_i / sqrt(w_i / c_i), using cross-products only.
        if c0 > b:
            return 1
        if c1 > b:
            return 0
        return 0 if a[0]**2*c0*w1 <= d[0]**2*c1*w0 else 1

    root = start(n0), start(n1), cap
    assert not good(root[0][2],root[1][2])
    # Check the optimistic frontier against full integer enumeration at the root.
    low = optimistic(root[0],cap//c0)
    high = optimistic(root[1],cap//c1)
    for budget in range(cap+1):
        brute = any(good(x,y) for i,x in enumerate(low)
                    for j,y in enumerate(high) if i*c0+j*c1 <= budget)
        assert brute == possible(root[0],root[1],budget,'joint')
    values = {}
    rows = []
    for method in METHODS + (('oracle_raw',) if unpruned_check else ()):
        adaptive = method.startswith('oracle')
        optimal = adaptive or method == 'fixed_oracle'
        rule = {'oracle':'joint', 'oracle_raw':'none', 'fixed_oracle':'joint'}.get(method,method)
        @lru_cache(None)
        def dp(a,d,b):
            # Return (qualifying probability, expected future spend) * DEN**b.
            if good(a[2],d[2]):
                return powers[b], 0
            if b < min(prices) or not possible(a,d,b,rule):
                return 0,0
            arms = (0,1) if adaptive else (fixed(a,d,b),)
            best = (0,0)
            for i in arms:
                c = prices[i]
                if c > b:
                    continue
                h = case.failures[i]
                if i == 0:
                    ps,ks = dp(obs(a,0),d,b-c)
                    pf,kf = dp(obs(a,1),d,b-c)
                else:
                    ps,ks = dp(a,obs(d,0),b-c)
                    pf,kf = dp(a,obs(d,1),b-c)
                p = ((DEN-h)*ps+h*pf)*powers[c-1]
                k = c*powers[b] + ((DEN-h)*ks+h*kf)*powers[c-1]
                assert 0 <= p <= powers[b] and 0 <= k <= b*powers[b]
                # On ties, prefer stopping, then action zero.
                if not optimal or R*p - k > R*best[0] - best[1]:
                    best = p,k
            return best
        p,k = dp(*root)
        states = dp.cache_info().currsize
        values[method] = (p,k)
        dp.cache_clear()
        if method != 'oracle_raw':
            z = powers[cap]
            rows.append((case.name, cap, method, decimal(p,z),decimal(k,z),
                         decimal(R*p-k,z),states,p,k,z))
    assert len({values[m][0] for m in FIXED}) == 1
    costs = [values[m][1] for m in FIXED]
    assert all(x >= y for x,y in zip(costs,costs[1:]))
    def reward(m):
        p,k = values[m]
        return R*p-k
    assert reward('oracle') >= reward('fixed_oracle') >= max(0, reward('schedule'))
    if unpruned_check:
        assert values['oracle'] == values['oracle_raw']
    optimistic.cache_clear()
    return rows


def main():
    if not __debug__:
        raise RuntimeError('Run without -O to retain exact checks.')
    N = max(x.prior[i]+max(x.caps)//x.cost[i] for x in CASES for i in (0,1))
    U = make_endpoints(N)
    rows = []
    for x in CASES:
        for cap in x.caps:
            data = solve(x,cap,U,unpruned_check=True)
            rows.extend(data)
            for row in data:
                print(*row[:7],flush=True)
    with (HERE/'oracle.csv').open('w',newline='',encoding='utf-8') as stream:
        w = csv.writer(stream,lineterminator='\n')
        w.writerow(['design','budget','method','probability','expected_cost',
                    'net_value','states','probability_numerator',
                    'cost_numerator','denominator'])
        w.writerows(rows)
    print('All exact checks passed.')

if __name__ == '__main__':
    main()
