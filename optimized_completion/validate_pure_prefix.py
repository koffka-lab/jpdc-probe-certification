"""Reconstruct distinct prefixes once, checking every workflow and each stop.

The original non-deduplicated bound independently checks structural stops.
"""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import json,gzip,hashlib,argparse
from pathlib import Path
import numpy as np
from controller import v,Stream
from pooled import pooled_bound
P=Path(__file__).resolve().parent;ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int);args=ap.parse_args();files=sorted((P/'pure_records_1024').glob('*.json.gz'))
if args.limit:files=files[:args.limit]
else:assert len(files)==640
for name,sha in json.loads((P/'PURE_1024_FREEZE.json').read_text())['sha256'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==sha,name
states=unique_states=workflows=stops=prefix=generated=coverage_bad=distinct_bad=0;maxcosterror=0.;reasons={};losses=[]
for f in files:
 z=json.load(gzip.open(f));e=z['contract'];C=e['C'];cost=np.array(e['costs']);a=e['target'];w=np.array(e['weights']);B=e['budget'];L=e['L'];reference=z['runs']['variance'];longest=max(z['runs'].values(),key=lambda r:len(r['records']))['records'];n=np.zeros((C,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));paid=base=0.;sample=z['index']%40==0;stream=Stream(e) if sample else None
 truth=np.stack([e['b'],e['q'],e['p']],-1)
 for step,rec in enumerate(longest):
  dn,dj,dk=[np.array(x,int) for x in rec];assert np.all((0<=dk)&(dk<=dj)&(dj<=dn))
  if step==0:assert np.array_equal(dn[:,0],e['prior']) and not dn[:,1].any()
  else:
   risk=v.target_bounds(s,a);active=risk>.15
   if not active.any():active[:]=True
   per=min(50,int(max(0,B-(paid-base))//np.sum(cost.max(-1)*active)));assert per>=1;count=active.astype(int)*per;u,_=v.choose(s,a,cost,w,count,active);n1=np.rint(count*u).astype(int);assert np.array_equal(dn,np.stack([count-n1,n1],-1));assert float(np.sum(dn*cost))<=B-(paid-base)+1e-6
  if sample:
   for c,i in np.argwhere(dn>0):assert np.array_equal(stream.get(c,i,int(s.n[c,i]),int(dn[c,i])),[dj[c,i],dk[c,i]])
   generated+=1
  paid+=float(np.sum(dn+dj*(cost-1)));v.update(s,dn,dj,dk,cost);unique_states+=1
  if step==0:base=paid;admitted=bool(s.up[:,0].max()<=.15)
  risk=v.target_bounds(s,a);bad=int(np.any((truth<s.lo-1e-10)|(truth>s.up+1e-10)));distinct_bad+=bad
  for method,r in z['runs'].items():
   if step>=len(r['records']):continue
   assert r['records'][step]==rec;prefix+=1;states+=1;coverage_bad+=bad
   if step<len(r['checks']):
    ch=r['checks'][step];assert ch['step']==step and abs(ch['opt']-(paid-base))<1e-6
    emp=(s.k+.5)/(s.n+1);ec=(1-a)*emp[:,0]+a*emp[:,1];threshold=bool(np.any((s.n.min(-1)>=24)&(ec>.20))) if method=='tuned' else bool(np.all(s.n>=256) and ec.max()>.16) if method=='guard256' else False;assert threshold==ch['threshold']
    gu=a*np.sum(w*(cost[:,0]-cost[:,1])*s.up[:,2]);assert ch['screen']==bool(not threshold and (ch['need']>B-ch['opt']+1e-8 or ch['opt']+ch['cpu']/.002+ch['need']>L*gu+1e-8))
    if ch['screen']:
     assert method in ['joint','priced_marginal_pure'];need=pooled_bound(s,a,cost,B-ch['opt'],simple=method=='priced_marginal_pure',segments=64)[0];assert abs(ch['need']-need)<1e-6;stops+=1
   if step!=len(r['records'])-1:continue
   workflows+=1;err=max(abs(base-r['base']),abs(paid-base-r['optional']));maxcosterror=max(maxcosterror,err);assert err<1e-5;assert abs(r['additional']-(paid-base+r['cpu']/.002))<1e-5
   gain=a*np.sum(w*(cost[:,0]-cost[:,1])*np.array(e['p']));br=np.sum(w*(1+(cost[:,0]-1)*np.array(e['p'])));total=base+L*br+r['additional']-r['success']*L*gain;assert abs(total-r['total'])<1e-5;assert r['admitted']==admitted
   reason=r['reason'];reasons[reason]=reasons.get(reason,0)+1
   if r['success']:assert reason=='certified' and risk.max()<=.15+1e-12 and L*r['gain_lower']>=r['additional']-1e-4
   if reason=='structural_stop':assert r['checks'][-1]['screen']
   if reason=='threshold_stop':assert r['checks'][-1]['threshold']
   if reason=='baseline_failed':assert not admitted
   if reason=='iteration_limit':assert len(r['records'])==301
   if reason=='target_excluded':assert np.any((1-a)*s.lo[:,0]+a*s.lo[:,1]>.15)
   if reason=='budget':
    active=risk>.15
    if not active.any():active[:]=True
    assert int(max(0,B-(paid-base))//np.sum(cost.max(-1)*active))<1
   if reference['success'] and not r['success']:losses.append(dict(index=z['index'],method=method,cell=e['cell']))
 if z['index']%40==39:print('validated',z['index']+1,'contracts',flush=True)
result=dict(status='PASS',contracts=len(files),workflows=workflows,acquired_states=states,distinct_prefix_states_reconstructed=unique_states,shared_prefix_checks=prefix,regenerated_record_checks=generated,structural_stops_recomputed=stops,max_ledger_error=maxcosterror,states_with_any_truth_outside_confidence=coverage_bad,distinct_states_with_any_truth_outside_confidence=distinct_bad,termination=reasons,losses_vs_reference=losses)
name='pure_validation_1024_partial.json' if args.limit else 'pure_validation_1024.json';(P/name).write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='losses_vs_reference'},indent=2));print('losses',len(losses))
