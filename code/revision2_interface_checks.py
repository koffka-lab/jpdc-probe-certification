"""Deterministic interface/resource fixtures; not additional research contracts."""
from pathlib import Path
import json
from evidence_compatibility import REQUIRED,fingerprint,reuse_check
from acquisition_v2 import ROOT,CellProvider,run
out=ROOT/'results/revision2/analysis';out.mkdir(parents=True,exist_ok=True)
cfg=dict(workload_law='shared-v1',workers=9,continuations=['reactive','wait2'],payload=32768,timing_unit=.002,transport=dict(path='loopback',congestion='bbr',socket_buffer=65536),contention='idle',affinity=[0,1],model_protocol='fixed-audit/evolving-deployment',implementation_hash='fixture-only')
record=dict(configuration=fingerprint(cfg),usable_rounds=60000)
assert reuse_check(record,cfg,10000,50000)['eligible']
assert not reuse_check(record,cfg,10000,50001)['eligible']
for k in REQUIRED:
 changed=cfg.copy();changed[k]=str(changed[k])+'_changed'
 assert not reuse_check(record,changed,0,1)['eligible']
for field in ['congestion','socket_buffer']:
 changed=dict(cfg,transport=dict(cfg['transport']));changed['transport'][field]='changed'
 assert not reuse_check(record,changed,0,1)['eligible']
try:fingerprint({})
except ValueError:pass
else:raise AssertionError('Incomplete configuration accepted')
(out/'compatibility_validation.json').write_text(json.dumps(dict(changed_fields_rejected=len(REQUIRED),nested_transport_fields_rejected=2,expiry_boundary_passed=True,incomplete_config_rejected=True,scope='Metadata and user-supplied expiry guard; no inference of stable outcome law'),indent=2))
env=dict(b=[.03,.03],q=[.3,.38],p=[.65,.65],cost=[4,2],weights=[.5,.5])
a=run(CellProvider(97701,env),L=1)
assert a['admitted'] and not a['success'] and a['reason']=='cap' and a['optional']==0
bad=dict(env,b=[.4,.4]);d=run(CellProvider(97702,bad))
assert not d['admitted'] and d['reason']=='baseline_failed' and d['optional']==0
(out/'resource_fixtures.json').write_text(json.dumps(dict(insufficient_budget=a['reason'],failed_baseline=d['reason'],unacquired_optional_observations=0),indent=2))
print('Resource and compatibility fixtures: PASS')
