"""Reconstruct ledgers, confidence gates, and threshold eligibility independently."""
from pathlib import Path
import json,gzip,sys
import numpy as np
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P));from study import v,required_counts
count=0;observations=0;structural_stops=0;threshold_stops={m:0 for m in ['threshold','threshold_warm16','threshold_warm64']};lost=[];rescue_records=[]
paths=sorted((P/'records').glob('*.json.gz'));assert len(paths)==960
for f in paths:
 d=json.loads(gzip.decompress(f.read_bytes()));e=d['contract'];C=e['C'];a=e['target'];cost=np.array(e['costs']);w=np.array(e['weights']);n=np.zeros((C,2),int)
 s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));states=[];paid=0.;base=None
 for j,row in enumerate(d['runs']['variance']['records']):
  dn,dj,dk=map(np.array,row);assert np.all(0<=dk) and np.all(dk<=dj) and np.all(dj<=dn)
  paid+=float(np.sum(dn+(cost-1)*dj));v.update(s,dn,dj,dk,cost);assert abs(paid-float(s.paid))<1e-6
  count+=1;observations+=int(dn.sum());states.append(s.copy())
  if j==0:base=paid
 for method,z in d['runs'].items():
  state=states[len(z['records'])-1];opt=float(state.paid)-base;assert abs(opt-z['optional'])<1e-6
  risk=float(v.target_bounds(state,a).max());assert abs(risk-z['risk_upper'])<1e-10
  gl=a*np.sum(w*(cost[:,0]-cost[:,1])*state.lo[:,2]);assert abs(gl-z['gain_lower'])<1e-10
  assert z['admitted']==bool(states[0].up[:,0].max()<=.15)
  gain=a*np.sum(w*(cost[:,0]-cost[:,1])*np.array(e['p']));base_round=np.sum(w*(1+(cost[:,0]-1)*np.array(e['p'])))
  total=base+e['L']*base_round+opt+z['cpu']/.002-int(z['success'])*e['L']*gain;assert abs(total-z['total'])<1e-6
  if z['success']:assert risk<=.15 and e['L']*gl>=opt+z['cpu']/.002
  if z['reason']=='structural_stop':
   structural_stops+=1;c=z['checks'][-1];need=int(required_counts(state.n,state.k,state.up[:,:2],state.lo[:,:2],a,e['budget']-opt).sum());assert need==c['need']
   assert need>e['budget']-opt+1e-8 or opt+c['cpu']/.002+need>e['L']*c['gain_upper']+1e-8
   if d['runs']['variance']['success']:lost.append(e['seed'])
  if method.startswith('threshold') and z['reason']==method+'_stop':
   threshold_stops[method]+=1;warm={'threshold':0,'threshold_warm16':16,'threshold_warm64':64}[method];assert np.all(state.n>=warm)
   emp=(state.k+.5)/(state.n+1);value=float(np.max((1-a)*emp[:,0]+a*emp[:,1]));assert value>.16 and abs(value-z['checks'][-1]['empmax'])<1e-12
   if d['runs']['structural']['success']:rescue_records.append(dict(index=d['index'],cell=e['cell'],threshold=method,stopped_step=z['checks'][-1]['step'],minimum_probe_count=int(state.n[:,1].min()),empirical_max=value,final_structural_risk=d['runs']['structural']['risk_upper'],extra_acquisition=d['runs']['structural']['additional']-z['additional']))
assert not lost
report=dict(status='PASS',contracts=960,checkpoints=count,acquired_observations=observations,structural_stops=structural_stops,threshold_stops=threshold_stops,passing_variance_continuations_removed=lost,rescued_threshold_stops=len(rescue_records))
(P/'validation.json').write_text(json.dumps(report,indent=2));(P/'rescue_records.json').write_text(json.dumps(rescue_records,indent=2));print(report)
