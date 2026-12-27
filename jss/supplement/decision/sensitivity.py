"""Finite-layout sensitivity for the archived SQLite 256-block paired panel.

Use python -B sensitivity.py to create sensitivity.csv or pass --check to
compare against the archive. No resampling of layouts or new SQL outcomes.
"""
import csv
import sys
from pathlib import Path

import numpy as np
from scipy.stats import t

HERE = Path(__file__).resolve().parent
RELEASES = HERE.parent / 'releases'
SHARES = (0.10, 0.25, 0.50, 0.75, 0.90)


def interval(z):
    # Descriptive paired t interval across blocks with fixed layout weights.
    center = float(z.mean())
    radius = float(t.ppf(0.975, len(z)-1)*z.std(ddof=1)/np.sqrt(len(z)))
    return center, center-radius, center+radius


def ratio(numerator, denominator):
    return numerator/denominator if denominator else 'NA'


def panel():
    with (RELEASES/'risk.csv').open(newline='') as file:
        masks = {int(r['mask']): not int(r['bad']) for r in csv.DictReader(file)
                 if int(r['build']) == 0}
    good = np.array([masks[i] for i in range(8)], dtype=bool)
    assert np.array_equal(good, [False]*4+[True]*4)
    for batches in (24, 48, 96):
        with np.load(RELEASES/f'switch_{batches}.npz') as archive:
            names = list(archive['names'])
            direct = names.index('direct_per_call')
            switch = names.index('switch_joint')
            z = archive['trace'].astype(np.int64)[:, :, [direct,switch], :]
        assert z.shape == (256, 8, 2, 5)
        cost, qualified = z[:,:,:,0], z[:,:,:,1]
        assert (qualified[:,:,0] <= qualified[:,:,1]).all()
        assert (qualified[:,~good] == 0).all() and (cost <= batches*16).all()
        yield batches*16, good, cost, qualified*good[None,:,None]


def rows():
    for cap, good, cost, q in panel():
        for omitted in [None, *range(8)]:
            keep = np.array([k != omitted for k in range(8)])
            pos = (good & keep).astype(float)
            neg = (~good & keep).astype(float)
            pos /= pos.sum()
            neg /= neg.sum()
            dq = q[:,:,1]-q[:,:,0]
            dc = cost[:,:,1]-cost[:,:,0]
            positive_cost = float((dc@pos).mean())
            negative_cost = float((dc@neg).mean())
            crossing = ratio(negative_cost, negative_cost-positive_cost)
            if crossing != 'NA' and not 0 <= crossing <= 1:
                crossing = 'outside'
            for share in [None, *SHARES]:
                w = keep/keep.sum() if share is None else share*pos+(1-share)*neg
                assert np.isclose(w.sum(), 1) and np.all(w[~keep] == 0)
                gain, gl, gu = interval(dq@w)
                bill, bl, bu = interval(dc@w)
                d, s = (float((q[:,:,i]@w).mean()) for i in [0,1])
                cd, cs = (float((cost[:,:,i]@w).mean()) for i in [0,1])
                assert np.isclose(gain, s-d) and np.isclose(bill, cs-cd)
                assert np.isclose(bill, (w@good)*positive_cost+(1-w@good)*negative_cost)
                if cap == 768 and omitted is None and share is None:
                    assert (d,s,cd,cs) == (776/2048,905/2048,610640/2048,814480/2048)
                yield dict(cap=cap, omitted='none' if omitted is None else omitted,
                           weighting='equal' if share is None else 'class',
                           eligible_share=w@good, direct_yield=d,switch_yield=s,
                           gain=gain,gain_lo=gl,gain_hi=gu,
                           direct_bill=cd,switch_bill=cs,extra_bill=bill,
                           extra_bill_lo=bl,extra_bill_hi=bu,
                           incremental_price=ratio(bill,gain),
                           eligible_share_equal_bill=crossing,
                           **{f'weight_{i}':x for i,x in enumerate(w)})


def main():
    if not __debug__:
        raise SystemExit('Checks require assertions. Omit -O.')
    data = [{k:(f'{v:.12g}' if isinstance(v,float) else str(v)) for k,v in r.items()}
            for r in rows()]
    assert len(data) == 3*9*6
    path = HERE/'sensitivity.csv'
    if '--check' in sys.argv:
        with path.open(newline='') as file:
            assert list(csv.DictReader(file)) == data
    else:
        with path.open('w',newline='') as file:
            writer = csv.DictWriter(file, fieldnames=data[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
    print('Checked', len(data), 'weighted SQLite panel comparisons.')


if __name__ == '__main__':
    main()
