#!/usr/bin/env python3
"""Controlled service qualification fixtures. Run with Python 3.12, standard library only."""
import argparse
import csv
import hashlib
import json
import os
import platform
import random
import sqlite3
import sys
import time
import zlib
from collections import Counter
from pathlib import Path

N = 4096
FRAME = 4096
LEVELS = (9, 4, 1)
LIMITS = (72, 56, 40)
BATCH = ((32, 160), (48, 192))
SEED = 'qualification-v1-7126441'
HEADER = ('service','context','replicate','action','failure','elapsed_ns','value','valid','input_size')
CLOCK = time.perf_counter_ns


def rng(tag):
    return random.Random(SEED + ':' + tag)


def telemetry(r, c):
    n = r.randint(*BATCH[c])
    start = 1700000000 + r.randrange(30 * 86400)
    records = [
        {'clock': start + j, 'gateway': r.randrange(4), 'sensor': r.randrange(32),
         'request_id': '%012x' % r.getrandbits(48), 'power_mw': r.randrange(500, 5000),
         'latency_us': r.randrange(100, 50000), 'queue': r.randrange(64),
         'status': r.choice(('ok', 'ok', 'ok', 'ok', 'retry', 'queued'))}
        for j in range(n)]
    return json.dumps(records, separators=(',', ':')).encode('ascii')


def compression_case(data, a):
    if a == 3:
        # The fallback allows several raw frames. Only local framing is timed.
        chunks = [data[j:j+FRAME] for j in range(0, len(data), FRAME)]
        ok = max(map(len, chunks)) <= FRAME and b''.join(chunks) == data
        return int(not ok), len(data), int(ok)
    payload = zlib.compress(data, LEVELS[a])
    ok = zlib.decompress(payload) == data
    return int(not ok or len(payload) > FRAME), len(payload), int(ok)


def catalog():
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE offer(id INTEGER PRIMARY KEY, x INTEGER, y INTEGER, wait INTEGER)')
    r = rng('catalog')
    db.executemany('INSERT INTO offer VALUES(?,?,?,?)',
                   ((i, r.randrange(10000), r.randrange(10000), r.randrange(801))
                    for i in range(4096)))
    db.execute('CREATE INDEX by_x ON offer(x)')
    db.commit()
    db.execute('PRAGMA query_only=ON')
    return db


DIST = '((x-:x)*(x-:x)+(y-:y)*(y-:y))'
ORACLE = ('SELECT id FROM offer ORDER BY ' + DIST +
          '+:w*:w*wait*wait, id LIMIT 10')
PROJECT = 'SELECT id, ' + DIST + ' AS d, wait FROM offer '
BOX = ('WHERE x BETWEEN :x-1000 AND :x+1000 AND '
       'y BETWEEN :y-1000 AND :y+1000 ')
NEAR = 'ORDER BY d, id LIMIT :k'


def retrieval(db, point, c, a):
    p = {'x':point[0], 'y':point[1], 'w':2+c}
    if a == 3:
        return tuple(i for i, in db.execute(ORACLE, p))
    p['k'] = LIMITS[a]
    rows = db.execute(PROJECT+BOX+NEAR, p).fetchall()
    if len(rows) < p['k'] or rows[-1][1] > 1000**2:
        # Outside the box the xy distance exceeds 1000. A retry keeps the
        # shortlist exact under xy ranking even for queries near boundaries.
        rows = db.execute(PROJECT+NEAR, p).fetchall()
    scores = sorted((d+(p['w']*wait)**2, i) for i,d,wait in rows)
    return tuple(i for _,i in scores[:10])


def request(service, c, r, order, db):
    if service == 'compression':
        query = telemetry(r, c)
        size = len(query)
    else:
        query = r.randrange(10000), r.randrange(10000)
        size = 4096
    actions = list(range(4))
    order.shuffle(actions)
    measured = {}
    for a in actions:
        if service == 'compression':
            start = CLOCK()
            out = compression_case(query, a)
        else:
            start = CLOCK()
            out = retrieval(db, query, c, a)
        measured[a] = (CLOCK()-start, out)
    for a in range(4):
        ns, out = measured[a]
        if service == 'compression':
            failure, value, valid = out
        else:
            valid = int(len(out)==10 and len(set(out))==10 and all(0<=i<size for i in out))
            value = len(set(out).intersection(measured[3][1]))
            failure = int(not valid or value < 9)
        yield a, failure, ns, value, valid, size


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path('replay'))
    dest = parser.parse_args().output
    dest.mkdir(exist_ok=True,parents=True)
    out = [dest / name for name in ('observations.csv','fallback.csv','run.json')]
    if any(p.exists() for p in out):
        raise SystemExit('Please specify an empty output directory to preserve past records.')
    if hasattr(os, 'sched_setaffinity'):
        os.sched_setaffinity(0, {max(os.sched_getaffinity(0))})
    meta = dict(python=sys.version,platform=platform.platform(),zlib=zlib.ZLIB_RUNTIME_VERSION,
                sqlite=sqlite3.sqlite_version, timer=str(time.get_clock_info('perf_counter')),
                cpu=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,
                script_sha256=digest(Path(__file__)), seed=SEED, requests_per_context=N)
    db = catalog()
    counts = Counter()
    functional = hashlib.sha256()
    with out[0].open('x',newline='') as obs,out[1].open('x',newline='') as ref:
        writers = [csv.writer(f, lineterminator='\n') for f in (obs,ref)]
        for writer in writers:
            writer.writerow(HEADER)
        for service in ('compression','retrieval'):
            for c in range(2):
                tag = service + '/' + str(c)
                warm, warmorder = rng('warm/' + tag), rng('warmorder/' + tag)
                for _ in range(8):
                    list(request(service, c, warm, warmorder, db))
                r, order = rng('request/' + tag), rng('order/' + tag)
                for i in range(N):
                    for a, fail, ns, value, valid, size in request(service, c, r, order, db):
                        row = (service, c, i, a, fail, ns, value, valid, size)
                        writers[int(a==3)].writerow(row)
                        functional.update((','.join(map(str,row[:5]+row[6:]))+'\n').encode())
                        counts[(service,c,a)] += fail
    db.close()
    meta['functional_sha256'] = functional.hexdigest()
    meta['files'] = {p.name:digest(p) for p in out[:2]}
    out[2].write_text(json.dumps(meta,indent=2)+'\n')
    print(meta)
    for key in sorted(counts):
        print(key, counts[key], counts[key]/N)


if __name__=='__main__':
    main()
