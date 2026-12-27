"""Post hoc search for a counterexample. Separate from the fixed 40 cells."""
import csv
import sys
from fractions import Fraction as F
from itertools import product
from math import comb

from study import ROOT, UNIT, crossed, forward, optimal

START = ((37, 0), (22, 0), (15, 0))


def run():
    assert not any(crossed(True, n, 0) for n in range(1, 38))
    assert not any(crossed(False, n, 0) for n in range(1, 23))
    pilot = [(25,10,5), (10,5,1), (10,20,1), (50,5,5), (75,20,1)]
    scan = list(product(range(10,61,5), [1,2,5,10], [1]))
    for group, laws, caps in [('initial',pilot,range(21,26)), ('grid',scan,range(21,29))]:
        for law in laws:
            prefix, d0 = optimal(1, law, False, False)
            free, d1 = optimal(1, law, True, False)
            for cap in caps:
                q0, c0 = [F(x, UNIT[cap]) for x in prefix(START, cap)]
                q1, c1 = [F(x, UNIT[cap]) for x in free(START, cap)]
                qa, ca, _, _ = forward(1, law, cap, 'pilotA', initial=START)
                assert q1 >= max(q0, qa)
                result = dict(group=group,w_A_pct=law[0],p_A_pct=law[1],
                              p_B_pct=law[2],cap=cap,strict=int(q1>q0))
                for key, x in [('prefix_Q',q0), ('prefix_C',c0), ('free_Q',q1),
                               ('free_C',c1), ('pilot_A_Q',qa), ('pilot_A_C',ca)]:
                    result[key] = f'{float(x):.10f}'
                if law == (50,2,1) and cap == 22:
                    assert qa == q1 > q0
                    assert (q0,c0) == forward(1,law,cap,'prefix',d0,START)[:2]
                    assert (q1,c1) == forward(1,law,cap,'free',d1,START)[:2]
                    print('Witness exact qualification probabilities',q0,qa)
                    event = F(comb(37,22), 2**37)*F(98,100)**22*F(99,100)**15
                    assert event*(qa-q0) > F(5,100000)
                    print('Event mass and ex ante gain at cap 59',
                          float(event),float(event*(qa-q0)))
                yield result
            prefix.cache_clear()
            free.cache_clear()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Checks require assertions. Omit -O.')
    results = list(run())
    path = ROOT/'exploration.csv'
    if '--check' in sys.argv:
        with path.open(newline='') as file:
            assert list(csv.DictReader(file)) == [{k:str(v) for k,v in d.items()} for d in results]
    else:
        with path.open('w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=results[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(results)
    print(len(results),'exploratory entries, including overlaps.')
