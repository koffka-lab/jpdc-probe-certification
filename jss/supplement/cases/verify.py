#!/usr/bin/env python3
"""Verify artifacts and cross-check independent reference calculations."""
import argparse
import csv
import hashlib
import json
import statistics
import sys
import subprocess
import tempfile
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
import measure as m
from unpack import unpack
unpack()

ROOT = Path(__file__).resolve().parent


def need(test, label):
    if not test:
        raise ValueError(label)


def check_records():
    meta = json.loads((ROOT/'run.json').read_text())
    need(m.digest(ROOT/'measure.py') == meta['script_sha256'], 'changed measurement code')
    for line in (ROOT/'PLAN.sha256').read_text().splitlines():
        checksum, name = line.split()
        need(m.digest(ROOT/name)==checksum, 'changed plan or script')
    records = {}
    for fn, expected in meta['files'].items():
        need(m.digest(ROOT/fn)==expected, 'changed file '+fn)
        with (ROOT/fn).open(newline='') as f:
            rdr = csv.reader(f)
            need(tuple(next(rdr))==m.HEADER, 'header')
            for s, *fields in rdr:
                c, i, a, fail, ns, value, valid, size = map(int,fields)
                k = (s,c,i,a)
                need(k not in records, 'duplicate action')
                need((a==3)==(fn=='fallback.csv'), 'incorrect file')
                need(valid==1 and ns>0 and size>0, 'malformed output')
                if s=='compression':
                    need(value>0 and (a!=3 or value==size), 'payload size')
                    need(fail==int(a!=3 and value>4096), 'quota flag')
                else:
                    need(s=='retrieval' and 0<=value<=10 and size==4096, 'query output')
                    need(fail==int(value<9) and (a!=3 or value==10), 'recall flag')
                records[k] = (fail,ns,value,valid,size)
    need(len(records)==65536,'row count')
    h = hashlib.sha256()
    for s in ('compression','retrieval'):
        for c in (0,1):
            for i in range(4096):
                for a in range(4):
                    k = (s,c,i,a)
                    fail,ns,value,valid,size = records[k]
                    h.update((','.join(map(str,(*k,fail,value,valid,size)))+'\n').encode())
            mix = 0
            for a,wt in enumerate((.5,.3,.2,0)):
                group = [records[(s,c,i,a)] for i in range(4096)]
                failures = sum(row[0] for row in group)
                elapsed = [row[1]/1000 for row in group]
                mix += wt*failures/4096
                print(s,c,a,'failures',failures,'median_us',statistics.median(elapsed),
                      'mean_us',round(statistics.mean(elapsed),4))
            print(s,c,'weighted empirical failure fraction',mix)
    need(h.hexdigest()==meta['functional_sha256'], 'functional digest')
    return records,meta


def check_sample(records):
    # Recompute case oracles and candidate scores on every 64th input. The
    # database query check uses no SQL and does not use any bounding box.
    g = m.rng('catalog')
    items = [(g.randrange(10000),g.randrange(10000),g.randrange(801),i)
             for i in range(4096)]
    for c in (0,1):
        gr = m.rng('request/retrieval/'+str(c))
        gc = m.rng('request/compression/'+str(c))
        for i in range(4096):
            x,y = gr.randrange(10000),gr.randrange(10000)
            data = m.telemetry(gc,c)
            if i%64:
                continue
            ranked = sorted(((u-x)**2+(v-y)**2,j,t) for u,v,t,j in items)
            def top(k):
                return {j for _,j in sorted((d+((2+c)*t)**2,j)
                                           for d,j,t in ranked[:k])[:10]}
            exact = top(4096)
            for a,k in enumerate((72,56,40,4096)):
                need(len(top(k)&exact)==records['retrieval',c,i,a][2], 'query reference')
            for a,level in enumerate((9,4,1)):
                encoder = zlib.compressobj(level)
                result = encoder.compress(data)+encoder.flush()
                need(len(result)==records['compression',c,i,a][2] and
                     zlib.decompress(result)==data, 'codec reference')
            need(len(data)==records['compression',c,i,3][2], 'raw bytes')
    print('Passed all record checks plus 128 inputs per service checked by a second calculation.')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--replay',action='store_true')
    args = parser.parse_args()
    rec, meta = check_records()
    check_sample(rec)
    if args.replay:
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            subprocess.run([sys.executable, str(ROOT/'measure.py'), '--output', tmp],
                           check=True,stdout=subprocess.DEVNULL)
            got = json.loads((Path(tmp)/'run.json').read_text())
            need(got['functional_sha256']==meta['functional_sha256'], 'full replay mismatch')
            print('Full functional replay reproduced all 65,536 records excluding elapsed times.')
