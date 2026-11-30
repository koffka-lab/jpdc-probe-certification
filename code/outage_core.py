"""Action-specific outage worlds, partial logs, finite policy LP and independent certification."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.stats import beta
import json,time
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results';R.mkdir(exist_ok=True)
ACTIONS=[(1.,0),(2.,0),(4.,0)]+[(d,m) for d in [2.,4.] for m in range(1,8)]
DEAD=np.array([a[0] for a in ACTIONS]);MASK=np.array([[bool(a[1]&(1<<g)) for g in range(3)] for a in ACTIONS]);NRES=MASK.sum(1);COST=DEAD+.3*NRES
HIST=np.array([[i//9,(i//3)%3,i%3] for i in range(27)]);COVERED=(HIST>0).all(1)
REGIMES=['independent_groups','shared_shocks'];METHODS=['short','middle','long','reserve_all','reactive','count_only','empirical','independent','static_cert','certified','ipw','oracle']
LABEL={'short':'Fixed short','middle':'Fixed middle','long':'Fixed long','reserve_all':'All reserves','reactive':'Reactive reserves','count_only':'Count-only stop','empirical':'Empirical adaptive','independent':'Product adaptive','static_cert':'Certified static','certified':'Certified adaptive','ipw':'Participation weighting','oracle':'Simulator oracle'}
RISK=.15;DELTA=.05

def worlds(n,seed,regime='shared_shocks',shift=0.,sticky=1):
 rng=np.random.default_rng(seed);b=(n+sticky-1)//sticky
 mode=rng.choice(3,size=(b,1 if regime=='shared_shocks' else 3),p=[.80-shift,.18,.02+shift]);mode=np.repeat(mode,sticky,axis=0)[:n];mode=np.broadcast_to(mode,(n,3))
 gateway=rng.random((b,3))<np.array([.04,.08,.16]);gateway=np.repeat(gateway,sticky,axis=0)[:n]
 backend=rng.random((b,3))<np.array([.003,.006,.009]);backend=np.repeat(backend,sticky,axis=0)[:n]
 rates=np.array([2.4,1.5,.85]);initial=.15+rng.exponential(size=(n,3,2))/rates[None,:,None]*np.where(mode==1,3.5,1)[:,:,None]
 initial[(gateway|backend|(mode==2)),:]=np.inf
 reserve=.10+rng.exponential(size=(n,3))/2*np.where(mode==1,1.4,1)
 reserve[backend|(mode==2)|(rng.random((n,3))<np.array([.01,.015,.02]))]=np.inf
 early=(initial<=1).sum(2);h=early@np.array([9,3,1])
 return dict(initial=initial,reserve=reserve,h=h.astype(int),early=early)

def outcome(w,a):
 # Reservation load delays only initial packets still outstanding at t=1.
 a=np.asarray(a);n=len(w['h'])
 if a.ndim==0:a=np.full(n,int(a))
 masks=MASK[a];k=NRES[a];deadline=DEAD[a]
 completion=np.where(w['initial']<=1,w['initial'],w['initial']+.15*k[:,None,None])
 initial_ok=completion<=deadline[:,None,None]
 reserve_completion=1+w['reserve']*(1+.25*np.maximum(k-1,0)[:,None])
 reserve_ok=masks&(reserve_completion<=deadline[:,None])
 counts=initial_ok.sum(2)+reserve_ok;fail=(counts==0).any(1)
 return dict(counts=counts,failure=fail,initial_ok=initial_ok,reserve_ok=reserve_ok,deadline=deadline,reserves=k,missing_mass=(counts==0).mean(1))

def subseed(seed,tag):
 return np.random.SeedSequence(seed.entropy,spawn_key=seed.spawn_key+(tag,)) if isinstance(seed,np.random.SeedSequence) else np.random.SeedSequence([seed,tag])

def log_worlds(n,seed,regime,sticky=1):
 w=worlds(n,subseed(seed,101),regime,sticky=sticky);rng=np.random.default_rng(subseed(seed,102));a=rng.integers(len(ACTIONS),size=n);o=outcome(w,a)
 # Only observed action outcomes are exposed to learning and calibration.
 return dict(h=w['h'],action=a,failure=o['failure'],counts=o['counts'],deadline=o['deadline'],reserves=o['reserves'])

def table(log):
 h,a,y=log['h'],log['action'],log['failure'];p=np.bincount(h,minlength=27)/len(h);q=np.ones((27,17));prod=q.copy();nn=np.zeros_like(q,dtype=int)
 for j in range(27):
  for k in range(17):
   ix=(h==j)&(a==k);n=ix.sum();nn[j,k]=n
   if n:
    q[j,k]=(y[ix].sum()+.5)/(n+1)
    groupmiss=(np.sum(log['counts'][ix]==0,axis=0)+.5)/(n+1);prod[j,k]=1-np.prod(1-groupmiss)
 # Stopping at the already-observed landmark is completely observed.
 q[:,0]=~COVERED;prod[:,0]=~COVERED
 q[COVERED,:]=0.;prod[COVERED,:]=0.
 return p,q,prod,nn

def truth_table(regime,n=250000):
 w=worlds(n,np.random.SeedSequence([99171,REGIMES.index(regime)]),regime);p=np.bincount(w['h'],minlength=27)/n;q=np.zeros((27,17))
 for a in range(17):
  o=outcome(w,a)
  q[:,a]=np.bincount(w['h'],weights=o['failure'],minlength=27)/np.maximum(1,np.bincount(w['h'],minlength=27))
 return p,q

def policy_lp(p,q,budget,cost=None):
 cost=COST if cost is None else np.asarray(cost)
 # Occupancy probabilities z(h,a); exactly one risk inequality.
 c=np.tile(cost,27);risk=q.ravel();eq=np.zeros((27,27*17))
 for h in range(27):eq[h,h*17:(h+1)*17]=1
 start=time.perf_counter();r=linprog(c,A_ub=risk[None],b_ub=[budget],A_eq=eq,b_eq=p,bounds=(0,None),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});elapsed=time.perf_counter()-start
 if not r.success:
  pol=np.eye(17)[q.argmin(1)];return pol,dict(feasible=False,cost=float(np.sum(p[:,None]*pol*cost)),risk=float(np.sum(p[:,None]*pol*q)),fractional_histories=0,seconds=elapsed)
 z=r.x.reshape(27,17);pol=np.divide(z,p[:,None],out=np.zeros_like(z),where=p[:,None]>0)
 pol[p==0,0]=1;pol=np.clip(pol,0,1);pol/=pol.sum(1)[:,None]
 residual=max(float(abs(z.sum(1)-p).max()),max(0,float((z*q).sum()-budget)))
 fractional=int(np.sum(((pol>1e-7).sum(1)>1)&(p>0)))
 assert residual<1e-7 and fractional<=1,(residual,fractional)
 dual=float(p@r.eqlin.marginals+budget*r.ineqlin.marginals[0]);assert abs(r.fun-dual)<1e-7
 return pol,dict(feasible=True,cost=float(r.fun),risk=float((z*q).sum()),fractional_histories=fractional,seconds=elapsed,primal_dual_gap=float(r.fun-dual),residual=residual)

def deterministic(actions):
 actions=np.broadcast_to(np.asarray(actions),(27,));return np.eye(17)[actions]

def draw_policy(policy,h,rng):
 # Independent policy coins are required for certification of randomized policies.
 return np.minimum((rng.random(len(h))[:,None]>np.cumsum(np.asarray(policy)[h],axis=1)).sum(1),16)

def upper(k,n,delta):return 1. if n==0 or k==n else float(beta.ppf(1-delta,k+1,n-k))

def certify(policy,log,delta,seed):
 a=draw_policy(policy,log['h'],np.random.default_rng(seed));matched=log['action']==a;n=int(matched.sum());k=int(log['failure'][matched].sum())
 return dict(n=n,k=k,estimate=k/n if n else None,upper=upper(k,n,delta),acceptance=n/len(a))

def fixed_policies():
 all4=ACTIONS.index((4.,7));react=[]
 for h in HIST:
  m=sum(1<<g for g in range(3) if h[g]==0);react.append(0 if not m else ACTIONS.index((4.,m)))
 return dict(short=deterministic(0),middle=deterministic(1),long=deterministic(2),reserve_all=deterministic(all4),reactive=deterministic(react),count_only=deterministic(np.where(HIST.sum(1)>=3,0,1)),ipw=deterministic(2))

def build_contract(seed,regime,nplan=9000,ncal=9000,save=True):
 root=R/'contracts';root.mkdir(exist_ok=True);key=f'{regime}_{seed}_{nplan}_{ncal}';path=root/(key+'.json')
 if save and path.exists():return json.loads(path.read_text())
 idx=REGIMES.index(regime);plan=log_worlds(nplan,np.random.SeedSequence([seed,idx,201]),regime);cal=log_worlds(ncal,np.random.SeedSequence([seed,idx,202]),regime);p,q,productq,nn=table(plan)
 candidates=[];meta=[]
 for eps in [.04,.06,.08,.10,.12,.14,.16,.20,.30]:
  pol,info=policy_lp(p,q,eps);candidates.append(pol);meta.append(dict(type='adaptive',budget=eps,**info))
 for a in range(17):
  pol=deterministic(np.where(COVERED,0,a));candidates.append(pol);meta.append(dict(type='static',action=a,cost=float(np.sum(p[:,None]*pol*COST))))
 certs=[certify(pol,cal,DELTA/len(candidates),np.random.SeedSequence([seed,idx,203,k])) for k,pol in enumerate(candidates)]
 pols=fixed_policies();stats={}
 for method,indices in [('certified',range(9)),('static_cert',range(9,len(candidates)))]:
  ok=[k for k in indices if certs[k]['upper']<=RISK]
  if ok:
   best=min(ok,key=lambda k:meta[k]['cost']);pols[method]=candidates[best];stats[method]=dict(status='certified',index=best,**certs[best])
  else:
   pols[method]=deterministic(np.where(COVERED,0,ACTIONS.index((4.,7))));stats[method]=dict(status='uncertified_fallback',upper=1.,index=None)
 pols['empirical'],em=policy_lp(p,q,RISK);pols['independent'],im=policy_lp(p,productq,RISK)
 oraclepath=R/f'oracle_{regime}.npz'
 if oraclepath.exists():o=np.load(oraclepath);op,oq=o['p'],o['q']
 else:op,oq=truth_table(regime);np.savez_compressed(oraclepath,p=op,q=oq)
 pols['oracle'],om=policy_lp(op,oq,RISK)
 result=dict(seed=seed,regime=regime,nplan=nplan,ncal=ncal,risk_target=RISK,family_delta=DELTA,candidate_count=len(candidates),policies={k:v.tolist() for k,v in pols.items()},certificates=stats,candidates=[dict(**a,certificate=b) for a,b in zip(meta,certs)],planning_history_probability=p.tolist(),planning_joint_risk=q.tolist(),planning_product_risk=productq.tolist(),planning_counts=nn.tolist(),empirical_info=em,product_info=im,oracle_info=om,planning_audit_time=float(plan['deadline'].sum()),calibration_audit_time=float(cal['deadline'].sum()),audit_invitations=int(6*(nplan+ncal)+plan['reserves'].sum()+cal['reserves'].sum()))
 if save:
  path.write_text(json.dumps(result,indent=2));np.savez_compressed(root/(key+'_plan.npz'),**plan);np.savez_compressed(root/(key+'_calibration.npz'),**cal)
 return result

if __name__=='__main__':
 for regime in REGIMES:
  for seed in range(5):
   r=build_contract(seed,regime);print(regime,seed,r['certificates'],flush=True)

# A candidate-dependent logger is constructed before its independent audit begins.
def envelope_logger(policies):
 policies=np.asarray(policies);envelope=policies.max(0);z=envelope.sum(1);rho=envelope/z[:,None];nu=1/float(z.max());return rho,nu

def certify_thinned(policy,log,rho,nu,delta,seed):
 h,a=log['h'],log['action'];prob=nu*np.asarray(policy)[h,a]/rho[h,a];assert np.all(prob<=1+1e-10)
 matched=np.random.default_rng(seed).random(len(h))<np.minimum(1,prob);n=int(matched.sum());k=int(log['failure'][matched].sum())
 return dict(n=n,k=k,estimate=k/n if n else None,upper=upper(k,n,delta),acceptance=n/len(h))

def log_with_rho(n,seed,regime,rho,sticky=1,shift=0.):
 w=worlds(n,subseed(seed,101),regime,sticky=sticky,shift=shift);a=draw_policy(rho,w['h'],np.random.default_rng(subseed(seed,102)));o=outcome(w,a)
 return dict(h=w['h'],action=a,failure=o['failure'],counts=o['counts'],deadline=o['deadline'],reserves=o['reserves'])

def build_envelope(seed,regime,ncal=9000):
 root=R/'contracts';key=f'{regime}_{seed}_envelope_{ncal}';path=root/(key+'.json')
 if path.exists():return json.loads(path.read_text())
 base=build_contract(seed,regime);p=np.array(base['planning_history_probability']);q=np.array(base['planning_joint_risk']);pols=[policy_lp(p,q,x)[0] for x in [.04,.06,.08,.10,.12,.14,.16,.20,.30]];rho,nu=envelope_logger(pols)
 log=log_with_rho(ncal,np.random.SeedSequence([seed,REGIMES.index(regime),205]),regime,rho);certs=[certify_thinned(pol,log,rho,nu,DELTA/9,np.random.SeedSequence([seed,206,k])) for k,pol in enumerate(pols)];cost=[float(np.sum(p[:,None]*pol*COST)) for pol in pols];ok=[k for k,c in enumerate(certs) if c['upper']<=RISK]
 if ok:best=min(ok,key=lambda k:cost[k]);policy=pols[best];stat=dict(status='certified',index=best,**certs[best])
 else:policy=deterministic(np.where(COVERED,0,ACTIONS.index((4.,7))));stat=dict(status='uncertified_fallback',upper=1.,index=None)
 result=dict(policy=policy.tolist(),certificate=stat,logger=rho.tolist(),common_acceptance=nu,candidate_certificates=certs,audit_time=float(log['deadline'].sum()),audit_invitations=int(6*ncal+log['reserves'].sum()),ncal=ncal)
 path.write_text(json.dumps(result,indent=2));np.savez_compressed(root/(key+'_calibration.npz'),**log);return result
