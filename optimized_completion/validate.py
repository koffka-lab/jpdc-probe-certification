"""Independent ledger and decision reconstruction from every retained action record."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import sys,json,gzip,hashlib,argparse
from pathlib import Path
import numpy as np
from controller import v,Stream
from bounds_core import required_counts
from pooled import pooled_bound
P=Path(__file__).resolve().parent;ap=argparse.ArgumentParser();ap.add_argument('--scaling',action='store_true');args=ap.parse_args();folder='scaling_records' if args.scaling else 'records';files=sorted((P/folder).glob('*.json.gz'));assert len(files)==(256 if args.scaling else 960)
for name,sha in json.loads((P/'FREEZE.json').read_text())['sha256'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==sha,name
states=workflows=stops=prefix=generated=0;coverage_bad=0;maxcosterror=0.;reasons={};losses=[]
for f in files:
 z=json.load(gzip.open(f));e=z['contract'];C=e['C'];cost=np.array(e['costs']);a=e['target'];w=np.array(e['weights']);B=e['budget'];L=e['L'];ref=z['runs']['variance'];sample=z['index']%120==0 if not args.scaling else z['index']%64==0;stream=Stream(e) if sample else None
 for method,r in z['runs'].items():
  workflows+=1;n=np.zeros((C,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));paid=0.;base=0.
  for step,rec in enumerate(r['records']):
   dn,dj,dk=[np.array(x,int) for x in rec];assert np.all((0<=dk)&(dk<=dj)&(dj<=dn))
   if step==0:assert np.array_equal(dn[:,0],e['prior']) and not dn[:,1].any()
   else:
    risk=v.target_bounds(s,a);active=risk>.15
    if not active.any():active[:]=True
    per=min(50,int(max(0,B-(paid-base))//np.sum(cost.max(-1)*active)));assert per>=1;count=active.astype(int)*per;u,_=v.choose(s,a,cost,w,count,active);n1=np.rint(count*u).astype(int);assert np.array_equal(dn,np.stack([count-n1,n1],-1))
    assert float(np.sum(dn*cost))<=B-(paid-base)+1e-6
   if sample:
    for c,i in np.argwhere(dn>0):assert np.array_equal(stream.get(c,i,int(s.n[c,i]),int(dn[c,i])),[dj[c,i],dk[c,i]])
    generated+=1
   if step<min(len(ref['records']),len(r['records'])):assert rec==ref['records'][step];prefix+=1
   paid+=float(np.sum(dn+dj*(cost-1)));v.update(s,dn,dj,dk,cost);states+=1
   if step==0:base=paid
   truth=np.stack([e['b'],e['q'],e['p']],-1);coverage_bad+=int(np.any((truth<s.lo-1e-10)|(truth>s.up+1e-10)))
   if step<len(r['checks']):
    ch=r['checks'][step];assert ch['step']==step;assert abs(ch['opt']-(paid-base))<1e-6
    emp=(s.k+.5)/(s.n+1);ec=(1-a)*emp[:,0]+a*emp[:,1];tuned=method in ['tuned','marginal','priced_marginal','joint_tuned'];threshold=bool(np.any((s.n.min(-1)>=24)&(ec>.20))) if tuned else bool(np.all(s.n>=int(method[5:])) and ec.max()>.16) if method.startswith('guard') else False;assert threshold==ch['threshold']
    if ch['screen']:
     need=float(required_counts(s.n,s.k,s.up[:,:2],s.lo[:,:2],a,B-ch['opt']).sum()) if method=='marginal' else pooled_bound(s,a,cost,B-ch['opt'],simple=method=='priced_marginal',segments=64)[0]
     assert abs(ch['need']-need)<1e-6;gu=a*np.sum(w*(cost[:,0]-cost[:,1])*s.up[:,2]);assert need>B-ch['opt']+1e-8 or ch['opt']+ch['cpu']/.002+need>L*gu+1e-8;stops+=1
  err=max(abs(base-r['base']),abs(paid-base-r['optional']));maxcosterror=max(maxcosterror,err);assert err<1e-5
  assert abs(r['additional']-(paid-base+r['cpu']/.002))<1e-5
  gain=a*np.sum(w*(cost[:,0]-cost[:,1])*np.array(e['p']));br=np.sum(w*(1+(cost[:,0]-1)*np.array(e['p'])));total=base+L*br+r['additional']-r['success']*L*gain;assert abs(total-r['total'])<1e-5
  reason=r['reason'];reasons[reason]=reasons.get(reason,0)+1;assert r['admitted']==bool(r['records'] and ref['admitted'])
  if r['success']:assert reason=='certified' and v.target_bounds(s,a).max()<=.15+1e-12 and L*r['gain_lower']>=r['additional']-1e-4
  if reason=='structural_stop':assert r['checks'][-1]['screen']
  if reason=='threshold_stop':assert r['checks'][-1]['threshold']
  if reason=='iteration_limit':assert len(r['records'])==301
  if reason=='target_excluded':assert np.any((1-a)*s.lo[:,0]+a*s.lo[:,1]>.15)
  if reason=='budget':
   active=v.target_bounds(s,a)>.15
   if not active.any():active[:]=True
   assert int(max(0,B-(paid-base))//np.sum(cost.max(-1)*active))<1
  if ref['success'] and not r['success']:losses.append(dict(index=z['index'],method=method,cell=e['cell']))
result=dict(status='PASS',contracts=len(files),workflows=workflows,acquired_states=states,shared_prefix_checks=prefix,regenerated_record_checks=generated,structural_stops_recomputed=stops,max_ledger_error=maxcosterror,states_with_any_truth_outside_confidence=coverage_bad,termination=reasons,losses_vs_reference=losses)
(P/('scaling_validation.json' if args.scaling else 'validation.json')).write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='losses_vs_reference'},indent=2));print('losses',len(losses))
