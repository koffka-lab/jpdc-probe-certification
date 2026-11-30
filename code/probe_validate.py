"""Independent ledger, confidence, evaluator and adaptive-null checks."""
import json,hashlib
from pathlib import Path
import numpy as np
from scipy.special import betaln
from scipy.optimize import brentq
from scipy.stats import beta
from audit_design import AOUT,COVERED,REACT,CHEAP,worlds,outcome,draw_policy,cs,SETS
from audit_exact import exact
ROOT=AOUT.parent.parent;OUT=AOUT/'analysis';OUT.mkdir(exist_ok=True)
def scalar(n,k,eta=.04/6):
 if n==0:return 0.,1.
 z=betaln(k+.5,n-k+.5)-betaln(.5,.5)-np.log(1/eta)
 def f(p):return z-k*np.log(p)-(n-k)*np.log1p(-p)
 mu=k/n
 low=0 if k==0 else brentq(f,1e-15,min(mu,1-1e-15),xtol=1e-13)
 up=1 if k==n else brentq(f,max(mu,1e-15),1-1e-15,xtol=1e-13)
 return low,up

def ledgers(splits=None):
 files=0;checkpoints=0;roots=0;baseline={};maxrisk=0.
 for split in (splits or ['confirmation_reuse','confirmation_cold','confirmation_target','confirmation_target_stress']):
  for path in sorted((AOUT/split).glob('result_*.json' if split=='physical' else '*.json')):
   d=json.loads(path.read_text());z={key:val for key,val in np.load(path.with_suffix('.npz')).items()};N=len(z['y']);assert N%100==0;nn=np.zeros((N//100,6),int);kk=nn.copy();n=np.zeros(6,int);k=n.copy();paid=np.cumsum(z['cost'].reshape(-1,100).sum(1));target='target' in d;baseN=d.get('base_n',d.get('prior'));bn=baseN//100;trace=d.get('trace',d.get('records',[]))
   for j in range(N//100):
    sl=slice(j*100,(j+1)*100)
    for c in range(2):
     ix=z['c'][sl]==c;n[4+c]+=ix.sum();k[4+c]+=(~COVERED[z['h'][sl][ix]]).sum()
     for a in range(2):
      ix=(z['c'][sl]==c)&(z['macro'][sl]==a);n[2*c+a]+=ix.sum();k[2*c+a]+=z['y'][sl][ix].sum()
    nn[j]=n;kk[j]=k
   ll,uu=cs(nn,kk);ll=np.maximum.accumulate(ll,axis=0);uu=np.minimum.accumulate(uu,axis=0)
   assert abs(paid[-1]-d['acquisition'])<1e-8;assert abs(paid[bn-1]-d['base_paid'])<1e-8;assert d['extra']<=min(.2*d['L'],20000)+1e-8
   key=(split,d['seed'],d['case']);digest=hashlib.sha256(b''.join(z[x][:baseN].tobytes() for x in ['h','macro','y','cost'])).hexdigest()
   if key in baseline:assert baseline[key]==digest
   else:baseline[key]=digest
   assert bool(uu[bn-1,[0,2]].max()<=.15)==d['admitted']
   for rec in trace:
    j=(rec['n'][4]+rec['n'][5])//100-1;assert np.array_equal(rec['n'],nn[j]);assert np.array_equal(rec['k'],kk[j]);assert np.allclose(rec.get('lower',rec.get('lo')),ll[j],atol=1e-11);assert np.allclose(rec.get('upper',rec.get('up')),uu[j],atol=1e-11);assert paid[j]==rec['paid'];checkpoints+=1
    if 'source' in rec:
     u=np.array(rec['source']);assert np.all((u>=0)&(u<=1));assert paid[j]-d['base_paid']+400<=min(.2*d['L'],20000)+1e-8
     if d['method'] in ['direct_plausible','direct_best','direct_empirical']:
      risk=ll[j,:4].reshape(2,2) if d['method']=='direct_plausible' else ((kk[j,:4]+.5)/(nn[j,:4]+1)).reshape(2,2)
      # Target controller clips means to its running confidence region.
      if target and d['method']=='direct_empirical':risk=np.clip((kk[j,:4]+.5)/(nn[j,:4]+1),ll[j,:4],uu[j,:4]).reshape(2,2)
      assert np.max((1-u)*risk[:,0]+u*risk[:,1])<=.15+1e-10
    if 'fn' in rec and (d['method']=='direct_target' or d['method'].startswith('frozen')):
     # Post-freeze counts exclude baseline and (end-to-end) pilot.
     offset=baseN+(0 if target else 100);stop=(j+1)*100
     for c in range(2):
      ix=z['c'][offset:stop]==c;assert rec['fn'][c]==int(ix.sum());assert rec['fk'][c]==int(z['y'][offset:stop][ix].sum())
   if files%73==0:
    for i in range(6):
     a,b=scalar(nn[-1,i],kk[-1,i]);rawlo,rawup=cs(nn[-1,i],kk[-1,i]);assert abs(a-rawlo)<1e-9 and abs(b-rawup)<1e-9;roots+=1
   pol=np.full(2,d['target']) if target and d['success'] else np.zeros(2) if target else np.array(d['policy'])
   if pol.sum()>0:
    bound=(1-pol)*uu[-1,[0,2]]+pol*uu[-1,[1,3]]
    if d['method'].startswith('frozen') and d['reason']=='frozen_certified':bound=np.minimum(bound,np.array(trace[-1]['fu']))
    if d['method']=='direct_target':bound=np.minimum(bound,np.array(trace[-1]['fu']))
    assert bound.max()<=.15+1e-10
    gain=float(np.mean(2*pol*ll[-1,4:]));assert d['L']*gain>=d['extra']-1e-8
   rr=[exact_cache[r] for r in SETS[d['case']]];risk=max((1-a)*x['risk_reactive']+a*x['risk_wait2'] for a,x in zip(pol,rr));maxrisk=max(maxrisk,risk) if split!='physical' else maxrisk;files+=1
   if files%1000==0:print("replayed",files,"files",flush=True)
 return dict(files=files,checkpoints=checkpoints,independent_scalar_roots=roots,baseline_stream_groups=len(baseline),maximum_true_selected_risk=maxrisk)
exact_cache={r:exact(r) for r in ['independent_groups','shared_shocks']}
def montecarlo():
 res=[]
 for ri,reg in enumerate(exact_cache):
  tot=np.zeros(3);N=1000000
  for j in range(10):
   w=worlds(100000,[90101,ri,j],reg);rg=np.random.default_rng([90102,ri,j]);tot[0]+=(~COVERED[w['h']]).sum()
   for a,p in enumerate([REACT,CHEAP]):tot[a+1]+=outcome(w,draw_policy(p,w['h'],rg))['failure'].sum()
  truth=np.array([exact_cache[reg][k] for k in ['missing','risk_reactive','risk_wait2']]);err=tot/N-truth;se=np.sqrt(truth*(1-truth)/N);assert np.all(abs(err)<5*se);res.append(dict(regime=reg,N=N,MC=(tot/N).tolist(),exact=truth.tolist(),z_scores=(err/se).tolist()))
 return res
def nullcheck():
 rng=np.random.default_rng(90103);R=10000;params=np.array([.05,.4,.085,.42,.58,.63]);n=np.zeros((R,6),int);k=n.copy();cross=np.zeros(R,bool)
 for step in range(300):
  score=(k+.5)/(n+1)+rng.random((R,6))*.3;cell=score.argmax(1) if step%2 else rng.integers(6,size=R);ii=np.arange(R);n[ii,cell]+=1;k[ii,cell]+=(rng.random(R)<params[cell]);lm=betaln(k+.5,n-k+.5)-betaln(.5,.5)-k*np.log(params)-(n-k)*np.log1p(-params);cross|=(lm>=np.log(6/.04)).any(1)
 count=int(cross.sum());return dict(paths=R,adaptive_steps=300,ever_any_excluded=count,rate=count/R,upper95=float(beta.ppf(.95,count+1,R-count)),family_budget=.04)
if __name__=='__main__':
 res=dict(ledger=ledgers(),monte_carlo=montecarlo(),adaptive_null=nullcheck());(OUT/'validation.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
