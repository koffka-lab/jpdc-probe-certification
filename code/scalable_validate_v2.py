"""Parallel replay of every full-acquisition extension record, without rerunning decisions."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from scalable_acquisition_v2 import *
import gzip,multiprocessing as mp,concurrent.futures

def init():
 identity=mp.current_process()._identity[0];os.sched_setaffinity(0,{2+(identity-1)%7})
def check(path):
 d=json.loads(gzip.decompress(path.read_bytes()));C=d['C'];co=np.array(d['env']['costs']);w=np.array(d['env']['weights']);a=d['env']['target'];nn=np.zeros((C,2),int);s=State(nn.copy(),nn.copy(),nn.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));base=0;checkpoints=0
 for i,rec in enumerate(d['records']):
  n,j,k=[np.array(rec[v]) for v in ['n','j','k']];assert (k>=0).all() and (k<=j).all() and (j<=n).all();assert np.array_equal(n.sum(-1),rec['count']);assert ((np.array(rec['u'])>=0)&(np.array(rec['u'])<=1)).all()
  if i:assert float(s.paid)-base+np.sum(np.array(rec['count'])*co.max(-1))<=d['cap']+1e-5
  update(s,n,j,k,co,d['method']=='target' and i>0)
  if i==0:base=float(s.paid);assert abs(base-d['baseline'])<1e-5;assert bool(s.up[:,0].max()<=EPS)==d['admitted']
  if i<len(d['trace']):
   row=d['trace'][i]
   assert abs(a*np.sum(w*(co[:,0]-co[:,1])*s.lo[:,2])-row['gain_lower'])<2e-11
   if 'search_info' in row and 'relative_gap' in row['search_info']:assert row['search_info']['relative_gap']<=1e-12
   if 'source' in row and d['method'] in ['direct_variance','mdp_direct']:
    u=np.array(row['source']);assert np.max((1-u)*s.lo[:,0]+u*s.lo[:,1])<=EPS+1e-10
   assert abs(float(s.paid)-base-row['optional'])<1e-5
   assert abs(target_bounds(s,a,d['method']=='target').max()-row['riskmax'])<2e-11
   checkpoints+=1
 assert abs(float(s.paid)-base-d['optional'])<1e-5;assert d['optional']<=d['cap']+1e-5
 assert d['controller_seconds']+1e-8>=d['source_search_seconds']+d['mdp_seconds']
 if d['success']:
  assert d['admitted'];assert target_bounds(s,a,d['method']=='target').max()<=EPS
  gl=a*np.sum(w*(co[:,0]-co[:,1])*s.lo[:,2]);assert d['L']*gl>=d['optional']+d['controller_seconds']/UNIT
  assert d['true_risk']<=EPS
 expected=d['baseline']+d['optional']+d['controller_seconds']/UNIT+(d['L']*(d['base_round']-d['success']*d['true_gain']) if d['admitted'] else 0)
 assert abs(expected-d['total'])<1e-5
 return dict(checkpoints=checkpoints,admitted=d['admitted'],success=d['success'],mdpcalls=d['mdp_calls'])
def main():
 for name in ['SCALING_V2_FREEZE.json']:
  freeze=json.loads((ROOT/name).read_text())
  for n,h in freeze['sha256'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
 paths=sorted((OUT/'confirmation_v2').glob('*.json.gz'));assert len(paths)==14400
 counts=dict(checkpoints=0,admitted=0,success=0,mdpcalls=0)
 with concurrent.futures.ProcessPoolExecutor(max_workers=7,initializer=init) as pool:
  for i,d in enumerate(pool.map(check,paths,chunksize=4)):
   for k,v in d.items():counts[k]+=v
   if (i+1)%500==0:print('Validated',i+1,flush=True)
 report=dict(status='PASS',workflows=len(paths),**counts,frozen_hashes='PASS',true_risks_of_selected_targets='all <= 0.15 in this experiment')
 dest=OUT/'analysis_v2';dest.mkdir(exist_ok=True);(dest/'validation.json').write_text(json.dumps(report,indent=2));print(report)
if __name__=='__main__':main()
