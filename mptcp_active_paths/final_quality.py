"""Supplementary completeness checks; never alter frozen outcomes or criteria."""
from pathlib import Path
import json,gzip,hashlib,random
import pandas as pd
P=Path(__file__).resolve().parent
A=json.loads((P/'analysis.json').read_text());D=pd.read_csv(P/'outcomes.csv');Z=pd.read_csv(P/'deployment_sizes_corrected.csv');PX=pd.read_csv(P/'path_bytes.csv')
assert A['blocks']==40 and A['workflows']==280 and D.block.nunique()==40
assert set(D.block)==set(range(40))
for block in range(40):
 b=json.loads(gzip.decompress((P/'records'/f'{block:03d}.json.gz').read_bytes()));assert b['block']==block
 rng=random.Random(15970000+block);counts=[4];rng.shuffle(counts)
 specs=[(q,m) for q in [96,6144] for m in ['guard256','priced_marginal_pure','joint']]+[(0,'immediate')];rng.shuffle(specs)
 assert [(r['quota'],r['method']) for r in b['epochs'][0]['runs']]==specs
assert not D.duplicated(['block','quota','method']).any()
assert (D.groupby('block').size()==7).all()
assert all(set(g.path)=={'p1','p2','p3','p4'} for _,g in PX.groupby(['block','quota','method']))
assert int(Z.n.sum())==int(D.deployment_records.sum())
assert int(Z.failures.sum())==int(D.deployment_failures.sum())
assert (D.acquisition_wall<=D.complete_job_wall).all()
assert (D.acquisition_bytes<=D.job_bytes).all()
assert (D.secondary_acquisition_bytes<=D.acquisition_bytes).all()
complete=bool((D.deployment_records==128).all())
freeze=json.loads((P/'FREEZE.json').read_text())
for n,h in freeze['sha256'].items():assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h,n
report=dict(status='PASS',complete_jobs=complete,requested_records=280*128,recorded_deployment_records=int(D.deployment_records.sum()),transport_errors=len(A['transport_errors']),frozen_sources_unchanged=True,randomized_workflow_order_verified=True,record_size_reconciliation=True,all_frozen_criteria_pass=A['all_criteria_pass'])
(P/'quality_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if not complete:raise RuntimeError('Incomplete deployment jobs retained: interpret cost comparisons explicitly before publication')
