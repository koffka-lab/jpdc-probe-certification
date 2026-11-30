"""Independent endpoint replay and record accounting for the major revision."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from concurrent.futures import ProcessPoolExecutor
from revision_core import *
from revision_data import raw,get
from outage_learning import Learner


def replay(path):
 x=json.loads(Path(path).read_text());key=x['key'];d=raw(x['dataset'],x['cohort']);model=np.load(V/'learning/models'/f'{key}.npz');net=Learner(d,x.get('model_seed',x['seed']),x['dataset'] in ['cifar10','fashion','femnist']);net.v=model['params'];metrics,pred,rec=net.evaluate(d['Xt'],d['yt']);assert np.array_equal(pred,model['predictions']),key;assert np.allclose(rec,model['class_recalls'],atol=0,rtol=0,equal_nan=True),key
 for k in ['accuracy','balanced_accuracy','worst_class']:assert abs(metrics[k]-x[k])<1e-12,(key,k)
 if x['dataset']=='femnist':
  um,up,_=net.evaluate(d['Xu'],d['yu']);assert np.array_equal(up,model['unseen_predictions']);assert abs(um['balanced_accuracy']-x['unseen_balanced_accuracy'])<1e-12
 f=pd.read_csv(V/'learning/rounds'/f'{key}.csv');T=x['rounds'];assert len(f)==T;seed=x.get('network_seed',x['seed']);sd=np.random.SeedSequence([seed,REGIMES.index(x['regime']),x['cohort']+1,2501]);w=worlds(T,sd,x['regime']);c=build(x['audit_seed'],x['regime'])['methods'][x['method']];pol=np.array(c['policy']) if x['match']=='none' else deterministic(ACTIONS.index((4.,7)));act=draw_policy(pol,w['h'],np.random.default_rng([seed,x['cohort']+1,2502]));o=outcome(w,act);assert np.array_equal(act,f.action);assert np.array_equal(w['h'],f.history);counts=[]
 for t in range(T):
  mask=MASK[act[t]];groups=np.r_[np.repeat(np.arange(3),2),np.flatnonzero(mask)];physical=np.r_[o['initial_ok'][t].ravel(),o['reserve_ok'][t,mask]];ok=physical.copy()
  if x['match']!='none':
   idx=np.random.default_rng([seed,t,2512]).permutation(np.flatnonzero(physical));n=min(3,len(idx));keep=[]
   if x['match']=='coverage':
    for g in range(3):
     z=idx[groups[idx]==g]
     if len(z):keep.append(int(z[0]))
    keep=(keep+[int(i) for i in idx if i not in keep])[:n]
   else:keep=idx[:n].tolist()
   ok[:]=False;ok[keep]=True
  counts.append(np.bincount(groups[ok],minlength=3))
 counts=np.array(counts);assert np.array_equal(f[['g0','g1','g2']],counts);assert np.array_equal(f[['physical_g0','physical_g1','physical_g2']],o['counts']);assert np.array_equal(f.failure,(counts==0).any(1));assert np.array_equal(f.invited,6+NRES[act]);uploads=np.isfinite(w['initial']).sum((1,2))+(np.isfinite(w['reserve'])&MASK[act]).sum(1);bytes=(6+NRES[act]+uploads)*(4*x['parameters']+16);assert np.array_equal(bytes,f.bytes);assert int(f.bytes.sum())==x['bytes'];assert abs(f.failure.mean()-x['failure'])<1e-12;assert int(model['invited'].sum())==int(f.invited.sum());assert int(model['received'].sum())==int(f.physical_received.sum());assert int(model['selected'].sum())==int(f.selected.sum())
 if x['match']=='none':assert x['admitted']==c['admitted'];assert x['admitted_deployment_rounds']==(T if c['admitted'] else 0)
 return dict(key=key,rounds=T,endpoint=True,network=True)

def audit_checks():
 candidates_checked=0
 for regime in REGIMES:
  for seed in range(30):
   c=build(seed,regime);idx=REGIMES.index(regime)
   for j,method in enumerate(METHODS2):
    x=c['methods'][method];log=dict(np.load(CON/f'{regime}_{seed}_9000_{method}_audit.npz'));K=x['K'];pols=np.array(x['candidates'])
    if x['logger'] is None:cert=[direct_cert(pol,{key:v[log['candidate']==k] for key,v in log.items()},DELTA/K) for k,pol in enumerate(pols)]
    else:cert=[certify_thinned(pol,log,np.array(x['logger']),x['acceptance'],DELTA/K,np.random.SeedSequence([seed,idx,1703,j,k])) for k,pol in enumerate(pols)]
    for old,new in zip(x['candidate_certificates'],cert):
     for key in ['n','k','upper']:assert abs(old[key]-new[key])<1e-12,(regime,seed,method,key)
    assert x['admitted']==any(z['upper']<=RISK for z in cert);candidates_checked+=len(cert)
   assert c['methods']['cheap9']['candidates']==c['methods']['normalized9']['candidates']==c['methods']['uniform9']['candidates']
 return candidates_checked

def physical_checks():
 summary=pd.read_csv(V/'tcp/summary.csv');assert len(summary) in [80,100,120];rounds=0;audits=0
 for path in sorted((V/'tcp').glob('*.json')):
  if path.name=='pilot.json':continue
  c=json.loads(path.read_text());d,_=get('har',c['seed']);adf=pd.read_csv(V/'tcp'/f"audits_{c['case']}_{c['seed']}.csv");assert len(adf)==(10100 if c['case']=='rich' else 4100);audits+=len(adf)
  for row in c['rows']:
   key=f"{c['case']}_{c['seed']}_{row['method']}";model=np.load(V/'tcp'/f'model_{key}.npz');net=Learner(d,c['seed'],False);net.v=model['params'];met,pred,rec=net.evaluate(d['Xt'],d['yt']);assert np.array_equal(pred,model['predictions']);assert abs(met['balanced_accuracy']-row['balanced_accuracy'])<1e-12;contract=c['contracts'][row['method']];assert contract['admitted']==any(x['upper']<=RISK for x in contract['candidate_certificates'])
   for ce in contract['candidate_certificates']:assert abs(ce['upper']-upper(ce['k'],ce['n'],DELTA/len(contract['candidate_certificates'])))<1e-12
   if row['admitted']:
    f=pd.read_csv(V/'tcp'/f'rounds_{key}.csv');assert len(f)==120;counts=np.array([json.loads(v) for v in f.counts]);assert np.array_equal(f.failure,(counts==0).any(1));assert np.array_equal(f.received,counts.sum(1));assert np.array_equal(f.wasted,f.invited-f.received);assert np.array_equal(f.wasted,f.canceled_computed+f.late_uploaded);assert row['training_bytes']==int(f.bytes_up.sum()+f.bytes_down.sum());assert abs(row['failure']-f.failure.mean())<1e-12;rounds+=120
   else:assert row['training_rounds']==0
 hard=pd.read_csv(V/'hard_budget.csv');assert len(hard)==5940;assert (hard.spent_waiting<=hard.waiting_cap+1e-10).all();assert (hard.loc[hard.admitted,'upper']<=RISK).all()
 return dict(models=len(summary),learning_rounds=rounds,audit_rounds=audits,admitted=int(summary.admitted.sum()))

def run():
 files=sorted((V/'learning/individual').glob('*.json'));assert len(files)==1119,len(files)
 with ProcessPoolExecutor(max_workers=5) as ex:rr=list(ex.map(replay,map(str,files)))
 print('Neural and network replay',len(rr),flush=True);nc=audit_checks();phy=physical_checks();co=json.loads((ROOT/'data/cohorts/provenance.json').read_text());writers=[]
 for x in co:
  import hashlib
  p=ROOT/'data/cohorts'/f"femnist_{x['cohort']}.npz";assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'];writers.extend(x['seen_writers']+x['unseen_writers']);d=dict(np.load(p));roles=[d[k] for k in ['X','Xv','Xt','Xu']];seen=set()
  for images in roles:
   h={hashlib.sha256(im.tobytes()).digest() for im in images};assert not h&seen;seen|=h
 assert len(writers)==len(set(writers))==1440
 main=json.loads((ROOT/'data/vision/provenance.json').read_text())[2]['writer_cohort'];assert not set(writers)&set(main['selected_writers']+main['unseen_writers'])
 g=pd.read_csv(V/'grouping_permutations.csv');assert len(g)==350 and (g.new_ari==1).all() and (g.new_changed_fraction==0).all()
 z=pd.read_csv(V/'smooth_comparison.csv');assert len(z)==1200 and (z.average_gradient_squared<=z.pathwise_bound+1e-12).all()
 result=dict(status='PASS',learning_models=len(rr),simulated_learning_rounds=sum(x['rounds'] for x in rr),audit_candidate_bounds=nc,independent_audit_contracts=60,physical=phy,cohort_writers=1440,group_permutations=350,smooth_paths=1200,scope='Saved endpoint prediction replay, simulated receipt regeneration, binomial recalculation, byte/count accounting, cohort separation. Not independent retraining or a proof of OS independence.');(V/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
if __name__=='__main__':
 import sys
 if '--physical-only' in sys.argv:
  result=json.loads((V/'verification.json').read_text());result['physical']=physical_checks();result['hard_budget_replays']=5940;result['all_waiting_caps_passed']=True;(V/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
 else:run()
