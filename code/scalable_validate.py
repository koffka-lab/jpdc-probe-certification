"""Replay every sufficient-count record; validate accounting and certification gates."""
import os
os.sched_setaffinity(0,{1})
from scalable_acquisition import *
count=0;checkpoints=0;admitted=0;replaced=0;mdpcalls=0
freeze=json.loads((ROOT/'SCALING_FREEZE.json').read_text())
for name,h in freeze['sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h
for path in sorted((OUT/'confirmation').glob('*.json')):
 d=json.loads(path.read_text());C=d['C'];co=np.array(d['env']['costs']);w=np.array(d['env']['weights']);a=d['env']['target'];nn=np.zeros((C,2),int);s=State(nn.copy(),nn.copy(),nn.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));base=0
 for i,rec in enumerate(d['records']):
  n,j,k=[np.array(rec[v]) for v in ['n','j','k']];assert (k>=0).all() and (k<=j).all() and (j<=n).all();assert np.array_equal(n.sum(-1),rec['count']);assert ((np.array(rec['u'])>=0)&(np.array(rec['u'])<=1)).all()
  if i:assert float(s.paid)-base+np.sum(np.array(rec['count'])*co.max(-1))<=d['cap']+1e-6
  update(s,n,j,k,co,d['method']=='target' and i>0)
  if i==0:base=float(s.paid);assert abs(base-d['baseline'])<1e-6;assert bool(s.up[:,0].max()<=EPS)==d['admitted']
  if i<len(d['trace']):
   row=d['trace'][i]
   for key in ['n','j','k','lo','up','fn','fk']:assert np.allclose(getattr(s,key),row[key],atol=2e-11,rtol=0),(path,key,i)
   assert abs(float(s.paid)-base-row['optional'])<1e-6
   assert abs(target_bounds(s,a,d['method']=='target').max()-row['riskmax'])<2e-11
   checkpoints+=1
 assert abs(float(s.paid)-base-d['optional'])<1e-6
 assert d['optional']<=d['cap']+1e-6
 assert d['controller_seconds']+1e-8>=d['source_search_seconds']+d['mdp_seconds']
 if d['success']:
  assert d['admitted'];assert target_bounds(s,a,d['method']=='target').max()<=EPS
  gl=a*np.sum(w*(co[:,0]-co[:,1])*s.lo[:,2]);assert d['L']*gl>=d['optional']+d['controller_seconds']/UNIT
  assert d['true_risk']<=EPS # empirical check, not proof against all statistical errors
 expected=d['baseline']+d['optional']+d['controller_seconds']/UNIT+(d['L']*(d['base_round']-d['success']*d['true_gain']) if d['admitted'] else 0)
 assert abs(expected-d['total'])<1e-6
 count+=1;admitted+=d['admitted'];replaced+=d['success'];mdpcalls+=d['mdp_calls']
assert count==5280
report=dict(status='PASS',workflows=count,checkpoints=checkpoints,baseline_admitted=admitted,replacements=replaced,mdp_calls=mdpcalls,frozen_hashes='PASS',true_risks_of_selected_targets='all <= 0.15 in this experiment',timing='All actual controller elapsed time charged; source and MDP times are subsets.')
(OUT/'analysis/validation.json').write_text(json.dumps(report,indent=2));print(report)
