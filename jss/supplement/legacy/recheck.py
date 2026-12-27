#!/usr/bin/env python3
"""Independent CPU aggregation from three previously recorded workflow ledgers."""
import argparse
import csv
import hashlib
import io
import json
import math
import statistics as stat
from pathlib import Path
from zipfile import ZipFile

from scipy.stats import t

HERE = Path(__file__).resolve().parent
DIGESTS = {
    'Analysis_Tables.zip':'01d268bf8a56de7c8bc2a8788b04dd6ea634f83cee75122d741715aace27b1dd',
    'MPTCP_Active_Path_Records.zip':'9a2222482aaa3697ac57bce68406cb153820d0b36a6607d3075c1546b6797c10',
    'GPU_Qualification_Record.zip':'f42d4667aa8cbeee1fc213a8653608409dc681cbb8c4076a993a573b70182ca7'
}
FIELDS = ['study','stratum','control','endpoint','pairs','joint_replacements',
          'control_replacements','joint_mean','control_mean','saving_percent',
          'paired_difference','interval_low','interval_high','bonferroni_divisor']


def check(test, name):
    if not test:
        raise ValueError(name)


def agree(x,y):
    check(math.isclose(float(x),float(y),abs_tol=1e-7,rel_tol=1e-8), (x,y))


def records(z,name):
    return list(csv.DictReader(io.StringIO(z.read(name).decode('utf-8'))))


def pair(rows, control, unit, n):
    groups = {}
    for row in rows:
        k = (int(row[unit]),row['method'])
        check(k not in groups, 'duplicate method and block')
        groups[k] = row
    ids = lambda arm: sorted(i for i,method in groups if method==arm)
    check(len(ids('joint'))==n and ids('joint')==ids(control),'unmatched blocks')
    return [(groups[i,'joint'],groups[i,control]) for i in ids('joint')]


def compare(study, stratum, control, metric, pairs, multiplicity, truth, success='success'):
    x,y = zip(*((float(a[metric]),float(b[metric])) for a,b in pairs))
    diffs = [a-b for a,b in zip(x,y)]
    n = len(pairs)
    m = stat.mean(diffs)
    h = t.ppf(1-.025/multiplicity,n-1)*stat.stdev(diffs)/math.sqrt(n)
    pct = 100*(1-stat.mean(x)/stat.mean(y)) if stat.mean(y) else math.nan
    for actual,want in zip([m,m-h,m+h,pct],truth):
        if want!='' and want is not None:
            agree(actual,want)
    counts = [sum(str(p[j][success])=='True' for p in pairs) for j in (0,1)]
    numeric = [stat.mean(x),stat.mean(y),pct,m,m-h,m+h]
    return [study,stratum,control,metric,n,*counts,*[format(v,'.10g') for v in numeric],multiplicity]


def simulation(z):
    root = 'pure_analysis_1024/'
    rows = records(z,root+'outcomes.csv')
    check(len(rows)==3200 and all(r['C']=='1024' for r in rows),'simulation dimensions')
    check(sum(r['method']=='joint' and r['success']=='True' for r in rows)==320,'success count')
    ref = records(z,root+'contrasts.csv')
    check(len(ref)==44,'simulation contrasts')
    output = []
    for row in ref:
        label,control = row['stratum'],row['comparator']
        def include(r):
            if label=='tight_feasible':
                return r['cell'] in ('baseline_shift_192','mixture_shift_192')
            if label=='supported':
                return r['kind']=='control' or r['cell'] in ('baseline_shift_1536','mixture_shift_1536')
            return label=='all' or label==r['cell']
        pp = pair(filter(include,rows),control,'index',int(row['n']))
        check(all(a['cell']==b['cell'] for a,b in pp),'paired cell')
        agree(sum(a['success']=='True' and b['success']=='False' for a,b in pp),row['gained'])
        agree(sum(a['success']=='False' and b['success']=='True' for a,b in pp),row['lost'])
        mult = 22 if control in ('guard256','priced_marginal_pure') else 1
        for metric in ('additional','total'):
            target = [row[metric+'_'+k] for k in ('difference','lo','hi')]
            target.append(100*float(row[metric+'_saving']))
            result = compare('simulation',label,control,metric,pp,mult,target)
            if label in ('all','supported','tight_feasible'):
                output.append(result)
    print('Simulation verified 3,200 workflows and 88 paired cost contrasts.')
    return output


def mptcp(z):
    root = 'mptcp_active_paths/'
    rows = records(z,root+'outcomes.csv')
    check(len(rows)==280 and all(r['paths']=='4' for r in rows),'transport dimensions')
    for r in rows:
        for k in ('acquisition','job'):
            endpoint = 'acquisition_wall' if k=='acquisition' else 'complete_job_wall'
            agree(r['renewal_'+k+'_wall'], float(r[endpoint])+float(r['historical_wall']))
    ref = records(z,root+'contrasts.csv')
    check(len(ref)==92,'transport contrasts')
    output = []
    for row in ref:
        q,c,k = row['quota'],row['control'],row['metric']
        pp = pair((r for r in rows if r['quota']==q),c,'block',40)
        if k=='replacement_discordance':
            agree(sum(a['replacement']=='False' and b['replacement']=='True' for a,b in pp),row['lost'])
            agree(sum(a['replacement']=='True' and b['replacement']=='False' for a,b in pp),row['gained'])
            continue
        result = compare('mptcp',q,c,k,pp,4,[row[v] for v in ('mean_difference','lo','hi','saving_pct')],
                         success='replacement')
        if k in ('acquisition_wall','complete_job_wall','renewal_acquisition_wall',
                 'renewal_job_wall','secondary_acquisition_bytes'):
            output.append(result)
    print('MPTCP verified 280 job charge identities, 88 paired endpoint contrasts and 4 replacement comparisons.')
    return output


def gpu(z):
    root = 'GPU_Qualification_Record/'
    rows = [json.loads(line) for line in
            z.read(root+'acquisition_confirmation/results/workflows.jsonl').splitlines()]
    check(len(rows)==384,'GPU dimensions')
    for r in rows:
        agree(r['charged_total'],sum(r[k] for k in
              ('renewal_wall','optional_wall','controller_wall','startup_wall','fixture_share')))
        agree(sum(r['service_outcomes']),r['service_passed'])
        check(len(r['service_outcomes'])==r['service_requests']==32,'validation size')
    refs = json.loads(z.read(root+'verified_comparisons.json'))
    check(len(refs)==18,'GPU contrasts')
    output = []
    for row in refs:
        tau,cap,control = row['tau'],row['cap'],row['control']
        pp = pair((r for r in rows if r['tau']==tau and r['cap']==cap),control,'block',16)
        check(all(a['success']==b['success'] and a['service_outcomes']==b['service_outcomes']
                  for a,b in pp),'GPU discordance')
        agree(sum(a['service_passed'] for a,b in pp),row['joint_service_passed'])
        agree(sum(b['service_passed'] for a,b in pp),row['control_service_passed'])
        mult = 3 if (tau,cap)==(.35,256) else 18
        result = compare('gpu',f'{tau}_{cap}',control,'charged_total',pp,mult,
                         [row['cost_difference'],*row['adjusted_cost_difference_interval'],
                          100*row['ratio_of_means_saving']])
        agree(result[5],row['joint_replacements'])
        agree(result[6],row['control_replacements'])
        output.append(result)
    print('GPU verified 384 charge identities, service vectors and 18 paired contrasts.')
    return output


def main():
    p = argparse.ArgumentParser()
    p.add_argument('inputs',type=Path,help='directory containing the three original ZIP files')
    p.add_argument('--output',type=Path,help='write a new summary to this unused path')
    a = p.parse_args()
    summary = []
    for name,run in zip(DIGESTS,(simulation,mptcp,gpu)):
        source = a.inputs/name
        check(hashlib.sha256(source.read_bytes()).hexdigest()==DIGESTS[name],name+' hash mismatch')
        with ZipFile(source) as archive:
            summary.extend(run(archive))
    if a.output:
        with a.output.open('x',newline='') as out:
            writer = csv.writer(out,lineterminator='\n')
            writer.writerows([FIELDS,*summary])
    saved = HERE/'summary.csv'
    if saved.exists():
        with saved.open(newline='') as h:
            expected = list(csv.reader(h))
        check(expected[0]==FIELDS and len(expected)==len(summary)+1,'summary dimensions')
        for got,want in zip(summary,expected[1:]):
            check(got[:4]==want[:4],'summary labels')
            for x,y in zip(got[4:],want[4:]):
                agree(x,y)
        print('Verified',len(summary),'summary rows.')


if __name__=='__main__':
    main()
