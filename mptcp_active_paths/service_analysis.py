"""Supplement the frozen analysis with all actual record sizes.

The frozen analysis retained the earlier paced study's [1,4,16] size labels.
Those labels omit the active study's 32/256-chunk records. This separate
correction retains the frozen source and its outputs, reconstructs sizes from
raw outcomes, and does not alter any prospective success criterion.
"""
from pathlib import Path
import gzip,json
import pandas as pd
P=Path(__file__).resolve().parent
rows=[]
for f in sorted((P/'records').glob('[0-9][0-9][0-9].json.gz')):
 b=json.loads(gzip.decompress(f.read_bytes()))
 for ep in b['epochs']:
  for r in ep.get('runs',[]):
   for c in r.get('deployment',[]):
    for size in ep['e']['sizes']:
     rr=[x for x in c['rows'] if x['chunks']==size]
     rows.append(dict(block=b['block'],paths=ep['e']['paths'],quota=r['quota'],method=r['method'],replacement=r['success'],context=c['c'],chunks=size,n=len(rr),failures=sum(x['k'] for x in rr),cancelled=sum(x['cancelled'] for x in rr),payload_bytes=4096*sum(x['sent'] for x in rr),timely_payload_bytes=4096*sum(x['chunks'] for x in rr if not x['k'])))
d=pd.DataFrame(rows)
assert len(d)>0
d.to_csv(P/'deployment_sizes_corrected.csv',index=False)
tot=d.groupby(['paths','quota','method','chunks'])[['n','failures','cancelled','payload_bytes','timely_payload_bytes']].sum().reset_index()
tot['failure_fraction']=tot.failures/tot.n
tot.to_csv(P/'size_summary_corrected.csv',index=False)
context=d.groupby(['paths','quota','method','context'])[['n','failures']].sum().sort_index()
frozen=pd.read_csv(P/'deployment_contexts.csv').groupby(['paths','quota','method','context'])[['n','failures']].sum().sort_index()
pd.testing.assert_frame_equal(context,frozen)
assert set(d.chunks)=={4,32,256}
(P/'ANALYSIS_CORRECTION.md').write_text('''# Record-size diagnostic correction

The frozen `analyze.py` has a diagnostic size-label error inherited from the
paced-record study: it enumerates chunks 1, 4 and 16 instead of this experiment's
4, 32 and 256. The original source and `deployment_sizes.csv` / `size_summary.csv`
are retained for transparent reconstruction, but those two incomplete size
tables must not be used to interpret this study.

`service_analysis.py` reconstructs every deployment record from the raw logs
and produces `deployment_sizes_corrected.csv` and `size_summary_corrected.csv`.
Counts and failures reconcile exactly to the frozen context-level outputs.
This correction was specified during the ongoing confirmation, before its
complete results. It changes no acquisition decision, raw outcome, interval,
prospective endpoint, success criterion or stopping condition.
''')
print(json.dumps(dict(status='PASS',records=int(d.n.sum()),failures=int(d.failures.sum()),sizes=sorted(d.chunks.unique().tolist()))))
