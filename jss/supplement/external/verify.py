"""Offline check of the public CPython panel. Pass --raw DIR to re-extract the input summaries."""
import argparse
import csv
from collections import defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parent
RELEASES = ['3.13.0', '3.13.1', '3.13.2']
KEYS = ['release', 'runner', 'benchmark', 'n_values', 'mean_s', 'median_s']
COLS = ['ref', 'new', 'metric', 'scope', 'pairs', 'gt5', 'gt10', 'gt20', 'geomean_time_ratio']
PREFIX = 'https://raw.githubusercontent.com/faster-cpython/benchmarking-public/4f8f80bf1d1905412375263501921b977c225001/'


def table(head, rows):
    file = io.StringIO()
    writer = csv.writer(file, lineterminator='\n')
    writer.writerow(head)
    writer.writerows(rows)
    return file.getvalue()


def extract(sources, raw):
    out, hosts = [], {}
    for src in sources:
        filename = src['url'].rsplit('/', 1)[-1]
        path = raw / filename
        data = path.read_bytes()
        assert hashlib.sha256(data).hexdigest() == src['sha256'], filename
        report = json.loads(data)
        m = report['metadata']
        assert src['host'] == hosts.setdefault(m['hostname'], 'H' + str(len(hosts)+1))
        assert m['commit_id'] == src['cpython_commit'] and m['platform'] == src['platform']
        assert (m['performance_version'], m['perf_version'], m['benchmark_hash']) == ('1.11.0', '2.8.1', '212362')
        for bench in report['benchmarks']:
            assert bench['metadata'].get('unit', m['unit']) == 'second'
            times = [t for run in bench['runs'] for t in run.get('values', [])]
            assert times and all(math.isfinite(t) and t > 0 for t in times)
            out.append((src['release'], src['runner'], bench['metadata']['name'], len(times),
                        f'{statistics.fmean(times):.14g}', f'{statistics.median(times):.14g}'))
    return table(KEYS, sorted(out))


def summarize(sources, rows):
    platforms = {(s['release'], s['runner']): s['platform'] for s in sources}
    runners = sorted({s['runner'] for s in sources})
    assert len(runners) == 6 and len(set(s['host'] for s in sources)) == 5
    assert len(platforms) == len(sources) == 18 and all(s['url'].startswith(PREFIX) for s in sources)
    panel = defaultdict(dict)
    for row in rows:
        cell = (row['release'], row['runner'])
        assert cell in platforms and row['benchmark'] not in panel[cell]
        panel[cell][row['benchmark']] = row
    assert set(panel) == set(platforms)
    common = sorted(set.intersection(*(set(d) for d in panel.values())))
    assert len(common) == 99 and len(rows) == 1837
    assert sum(int(x['n_values']) for x in rows) == 115260
    out = []
    for ref, new in [(RELEASES[0], RELEASES[1]), (RELEASES[1], RELEASES[2]), (RELEASES[0], RELEASES[2])]:
        for key in ['mean_s', 'median_s']:
            ratios = {r: [float(panel[new,r][b][key])/float(panel[ref,r][b][key]) for b in common]
                      for r in runners}
            matched = [r for r in runners if platforms[new,r] == platforms[ref,r]]
            groups = [(r, [r]) for r in runners] + [('all', runners), ('same_platform_string', matched)]
            for label, members in groups:
                vals = [v for r in members for v in ratios[r]]
                counts = [sum(q > cutoff for q in vals) for cutoff in (1.05, 1.10, 1.20)]
                geom = math.exp(statistics.fmean(math.log(v) for v in vals))
                out.append((ref, new, key, label, len(vals), *counts, f'{geom:.8f}'))
    return table(COLS, out)


def run():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--raw', type=Path, help='directory containing the 18 pinned JSON files')
    args = cli.parse_args()
    sources = list(csv.DictReader((ROOT / 'sources.csv').read_text().splitlines()))
    times = (ROOT / 'timing.csv').read_text()
    if args.raw:
        assert times == extract(sources, args.raw)
        print('Matched all 18 source hashes and every archived timing summary')
    summary = summarize(sources, list(csv.DictReader(times.splitlines())))
    assert summary == (ROOT / 'summary.csv').read_text()
    print('Verified 99 common CPython workloads, 6 configurations, 3 releases and 48 summaries.')


if __name__ == '__main__':
    run()
