"""Rebuild WebP labels, rational contract decisions and matched comparisons offline."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as F
from hashlib import sha256
import io
from itertools import combinations, product
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
VERSIONS = ('0.6.1', '1.5.0', '1.6.0')
Q = (25, 40, 50, 65)
N = 1197


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(name, key, dims, dtype):
    with np.load(ROOT/name, allow_pickle=False) as a:
        x = a[key]
    require(x.shape == dims and x.dtype == dtype, name+' '+key)
    return x


def audit():
    meta = json.loads((ROOT/'calibration.json').read_text())
    require(meta['plan_sha256'] == sha256((ROOT/'PLAN.md').read_bytes()).hexdigest(), 'changed plan')
    require(meta['calibration_size'] == 600 and meta['test_size'] == N and
            meta['calibration_build'] == '1.5.0' and meta['calibration_quality'] == 40 and
            meta['factors'] == [2, 4, 8] and meta['percentiles'] == [90, 82, 77] and
            meta['ranks'] == [540, 492, 462] and tuple(meta['qualities']) == Q, 'calibration design')
    for tag in ('encoder', 'decoder'):
        require(tuple(row[tag] for row in meta['builds']) == VERSIONS, tag)
    cal = read('calibration.npz', 'sse', (3, 600), np.int32)
    data = read('scores.npz', 'sse', (3, 4, 3, N), np.int32)
    y = read('profiles.npz', 'fail', (192, 3, N), np.uint8)
    settings = read('profiles.npz', 'settings', (192, 4), np.int32)
    for i, (k, cut) in enumerate(zip((540, 492, 462), meta['limits'])):
        max_sse = 3*255**2*(16 << i)**2
        require(cal[i].min() >= 0 and cal[i].max() <= max_sse and
                data[:, :, i].min() >= -2 and data[:, :, i].max() <= max_sse, 'SSE range')
        require((cal[i] < cut).sum() < k <= (cal[i] <= cut).sum(), 'nearest rank')
    require(len(meta['limits']) == 3, 'limits')
    cells = []
    for j, version in enumerate(VERSIONS):
        for k, q in enumerate(Q):
            for i, cut in enumerate(meta['limits']):
                z = data[j, k, i]
                cells.append([version, q, 'ABC'[i], cut, (z == -1).sum(), (z == -2).sum(),
                              (z == cut).sum(), (z > cut).sum(), ((z < 0) | (z > cut)).sum()])
    # Individual comparisons use Python integers and exact fractions, with no
    # vectorised lookup or rounding of either the risks or the signed distance.
    rows, keys, ids = [], {}, {}
    for n, (j, a, b, c) in enumerate(product(range(3), Q, Q, Q)):
        require(settings[n].tolist() == [j, a, b, c], 'setting order')
        scores = [data[j, Q.index(q), i] for i, q in enumerate((a, b, c))]
        counts = []
        for i, z in enumerate(scores):
            limit = meta['limits'][i]
            expected = bytes(int(not 0 <= int(s) <= limit) for s in z)
            require(expected == y[n, i].tobytes(), f'configuration {n} endpoint {i}')
            counts.append(expected.count(1))
        rate = [F(m, N) for m in counts]
        pool = sum(w*p for w, p in zip((6, 3, 1), rate))/10
        excess = [pool-F(3, 20)]+[p-F(1, 4) for p in rate]
        margin = max(excess)
        profile = ids.setdefault(y[n].tobytes(), len(ids))
        keys[j, a, b, c] = n
        rows.append([n, VERSIONS[j], a, b, c, profile, *counts, pool, *rate,
                     *[int(d > 0) for d in excess], int(margin <= 0), margin,
                     int(abs(margin) <= F(1, 40))])
    mult = Counter(r[5] for r in rows)
    for row in rows:
        row.append(mult[row[5]])
    # Expose matched changes for each pair of builds at identical settings and
    # each adjacent quality step with the build and other two settings fixed.
    contrasts = []
    flags = (data < 0) | (data > np.array(meta['limits'])[:, None])
    def compare(kind, build, lo, hi, pairs, before, after):
        # Each observed score contributes once within the varied factor.
        n = data[before].size
        changed_scores = np.count_nonzero(data[before] != data[after])
        changed_flags = np.count_nonzero(flags[before] != flags[after])
        profiles = gained = lost = 0
        for x, z in pairs:
            profiles += int(rows[x][5] != rows[z][5])
            gained += int(rows[z][17] > rows[x][17])
            lost += int(rows[z][17] < rows[x][17])
        contrasts.append([kind, build, lo, hi, n, changed_scores, changed_flags,
                          len(pairs), profiles, gained, lost])
    for j, k in combinations(range(3), 2):
        compare('build', 'all', VERSIONS[j], VERSIONS[k],
                [(keys[(j,)+qq], keys[(k,)+qq]) for qq in product(Q, repeat=3)], j, k)
    for j, version in enumerate(VERSIONS):
        for axis in range(1, 4):
            for lo, hi in zip(Q, Q[1:]):
                pairs = [(i, keys[key[:axis]+(hi,)+key[axis+1:]])
                         for key, i in keys.items() if key[0] == j and key[axis] == lo]
                compare('quality_'+'ABC'[axis-1], version, lo, hi, pairs,
                        (j, Q.index(lo), axis-1), (j, Q.index(hi), axis-1))
    summary = []
    for build in (*VERSIONS, 'all'):
        group = [r for r in rows if build == 'all' or r[1] == build]
        summary.append([build, len(group), len({r[5] for r in group}),
                        len({r[5] for r in group if r[17]}),
                        *[sum(r[i] for r in group) for i in (17, 13, 14, 15, 16, 19)],
                        sum(r[17]*r[19] for r in group)])
    return {
        'codec_cells.csv': ('build quality endpoint limit encode_errors decode_errors ties excessive failed', cells),
        'codec_settings.csv': ('configuration build qA qB qC profile nA nB nC risk_pool risk_A risk_B risk_C '
                               'violates_pool violates_A violates_B violates_C eligible max_excess near multiplicity', rows),
        'codec_contrasts.csv': ('factor build before after matched_scores changed_scores changed_flags '
                                'configuration_pairs changed_profiles gained_eligibility lost_eligibility', contrasts),
        'codec_summary.csv': ('build configurations profiles eligible_profiles eligible violates_pool '
                              'violates_A violates_B violates_C near near_eligible', summary)
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--save', action='store_true', help='regenerate the four summary CSVs')
    save = cli.parse_args().save
    for name, (header, rows) in audit().items():
        f = io.StringIO()
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(header.split())
        for row in rows:
            writer.writerow([format(float(x), '.12g') if isinstance(x, F) else x for x in row])
        path = ROOT/name
        if save:
            path.write_text(f.getvalue())
        require(path.read_text() == f.getvalue(), name)
        if name == 'codec_summary.csv':
            print(f.getvalue(), end='')
    print('PASS. Checked calibration ranks, 689,472 binary flags and all matched comparisons.')


if __name__ == '__main__':
    main()
