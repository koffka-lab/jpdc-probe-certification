"""Retrospective mathematical diagnostics; no controller or confirmation retuning."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from audit_exact import exact
from audit_design import AOUT
OUT=AOUT/'analysis'
z=exact('shared_shocks');b=z['risk_reactive'];q=z['risk_wait2'];eps=.15
rows=[]
for split in ['confirmation_target','confirmation_target_stress']:
 for f in sorted((AOUT/split).glob('*.json')):
  d=json.loads(f.read_text());a=d['target'];rr=d['records'];u0=np.array(rr[0]['up'])[[0,2]];u1=np.array(rr[-1]['up'])[[0,2]]
  rows.append(dict(split=split,seed=d['seed'],target=a,method=d['method'],success=d['success'],initial_floor=float(np.max((1-a)*u0+a*q)),final_floor=float(np.max((1-a)*u1+a*q)),initial_baseline_floor=bool(np.max((1-a)*u0+a*q)>eps),final_baseline_floor=bool(np.max((1-a)*u1+a*q)>eps)))
t=pd.DataFrame(rows);t.to_csv(OUT/'certificate_bottlenecks.csv',index=False)
agg=t.groupby(['target','method']).agg(contracts=('seed','size'),success=('success','sum'),initial_baseline_floor=('initial_baseline_floor','sum'),final_baseline_floor=('final_baseline_floor','sum')).reset_index();agg.to_csv(OUT/'certificate_bottleneck_summary.csv',index=False)
assert not t[(t.method!='direct_target') & t.success & t.final_baseline_floor].shape[0]
# Symbolic identities are checked numerically over a broad interior domain as a supplement to the proofs.
rng=np.random.default_rng(99117);max_gap_error=0.;max_kkt_regret=0.;count=10000
for _ in range(count):
 bb=rng.uniform(.001,.4);ee=rng.uniform(bb+.0001,.7);qq=rng.uniform(ee+.0001,.9999);uu=rng.uniform(bb,ee)
 true=(ee-bb)/(qq-bb);ceiling=(ee-uu)/(qq-uu)
 gap=(uu-bb)*(qq-ee)/((qq-bb)*(qq-uu));max_gap_error=max(max_gap_error,abs(true-ceiling-gap))
 assert 0<=ceiling<=true<=1
 a0=(ee-bb)/(1-bb);a=rng.uniform(a0,true);c0,c1=rng.uniform(.1,10,2);factor=1+(1-a)*c0/(a*c1);bound=1+(1-ee)*c0/((ee-bb)*c1)
 assert 1<factor<bound
 assert qq<(ee-(1-a)*bb)/a<1
for _ in range(500):
 a=rng.uniform(.02,.98);w=np.array([1-a,a]);v=rng.uniform(.001,.25,2);c=rng.uniform(.1,10,2);m=rng.uniform(1,10000,2);budget=rng.uniform(.01,10000)
 threshold=c[1]*(w[1]/w[0]*m[0]*np.sqrt(v[1]*c[0]/(v[0]*c[1]))-m[1])
 def fun(n0):return float(np.sum(w*w*v/(m+np.array([n0,(budget-c[0]*n0)/c[1]]))))
 opt=minimize_scalar(fun,bounds=(0,budget/c[0]),method='bounded',options={'xatol':1e-9})
 if budget<=threshold:
  regret=max(0.,fun(0)-opt.fun);max_kkt_regret=max(max_kkt_regret,regret);assert regret<1e-10
result=dict(status='PASS',scope='Post-confirmation algebra and oracle diagnostics, not new independent contracts or a priority proof',files=len(rows),algebra_cases=count,kkt_cases=500,max_ceiling_identity_error=max_gap_error,max_all_probe_variance_regret=max_kkt_regret,shared_parameters=z,known_baseline_zero_probe_threshold=(eps-b)/(1-b),true_target_boundary=(eps-b)/(q-b),strict_factor_upper=1+(1-eps)*z['wait_reactive']/((eps-b)*z['wait_wait2']),summary=agg.to_dict('records'))
(OUT/'mathematical_insight_audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
