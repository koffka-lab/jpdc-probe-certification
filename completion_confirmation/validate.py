"""Independent reconstruction of acquired records, shared bounds and stop gates."""
from pathlib import Path
import json,gzip,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent));from study import v,required_counts
p=Path(__file__).resolve().parent;count=0;observations=0;stops=0;passing_after_stop=[]
for f in sorted((p/'records').glob('*.json.gz')):
 d=json.loads(gzip.decompress(f.read_bytes()));e=d['contract'];C=e['C'];n=np.zeros((C,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));states=[];base=None
 for j,row in enumerate(d['runs']['variance']['records']):
  dn,dj,dk=map(np.array,row);assert np.all(0<=dk) and np.all(dk<=dj) and np.all(dj<=dn)
  v.update(s,dn,dj,dk,np.array(e['costs']));count+=1;observations+=int(dn.sum())
  if j==0:base=float(s.paid)
  states.append(s.copy())
 for method,z in d['runs'].items():
  state=states[len(z['records'])-1];opt=float(state.paid)-base
  assert abs(opt-z['optional'])<1e-6
  risk=float(v.target_bounds(state,.2).max());assert abs(risk-z['risk_upper'])<1e-10
  gl=.2*np.sum(np.array(e['weights'])*(np.array(e['costs'])[:,0]-np.array(e['costs'])[:,1])*state.lo[:,2]);assert abs(gl-z['gain_lower'])<1e-10
  if z['success']:assert risk<=.15 and e['L']*gl>=opt+z['cpu']/.002
  if method=='structural' and z['reason']=='structural_stop':
   stops+=1;c=z['checks'][-1];need=int(required_counts(state.n,state.k,state.up[:,:2],state.lo[:,:2],.2,e['budget']-opt).sum());assert need==c['need']
   assert need>e['budget']-opt+1e-8 or opt+c['cpu']/.002+need>e['L']*c['gain_upper']+1e-8
   if d['runs']['variance']['success']:passing_after_stop.append(e['seed'])
assert not passing_after_stop
report=dict(status='PASS',contracts=720,shared_prefix_checkpoints=count,acquired_observations=observations,structural_stops=stops,passing_variance_continuations_removed=passing_after_stop)
(p/'validation.json').write_text(json.dumps(report,indent=2));print(report)
