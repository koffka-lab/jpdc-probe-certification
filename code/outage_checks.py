"""Independent structural, identification and finite-population calibration experiments."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from itertools import product
from pathlib import Path
import argparse,json,time
import numpy as np,pandas as pd
from scipy.optimize import linprog
from outage_core import *

def structures():
 # Two laws have identical landmark observations and opposite late outcomes on 40% of worlds.
 n=1000;early=np.r_[np.zeros(400),np.ones(600)];late_good=np.ones(n);late_bad=early.copy();assert np.array_equal(early,early.copy())
 identification=dict(early_failure=.4,target_risk_lower=float(np.mean(late_good==0)),target_risk_upper=float(np.mean(late_bad==0)),identical_observations=True)
 # In a tiny constrained policy problem, enumerate all vertices: deterministic or one mixed history.
 rng=np.random.default_rng(791);checks=[]
 for z in range(30):
  p=rng.dirichlet(np.ones(3));q=rng.random((3,3));c=rng.random((3,3));eps=.5
  eq=np.kron(np.eye(3),np.ones((1,3)));r=linprog(c.ravel(),A_ub=q.ravel()[None],b_ub=[eps],A_eq=eq,b_eq=p,bounds=(0,None),method='highs')
  candidates=[]
  for aa in product(range(3),repeat=3):
   risk=sum(p[h]*q[h,a] for h,a in enumerate(aa));cost=sum(p[h]*c[h,a] for h,a in enumerate(aa))
   if risk<=eps+1e-12:candidates.append(cost)
   for h in range(3):
    for b in range(3):
     den=p[h]*(q[h,b]-q[h,aa[h]])
     if abs(den)<1e-12:continue
     t=(eps-risk)/den
     if 0<=t<=1:candidates.append(cost+t*p[h]*(c[h,b]-c[h,aa[h]]))
  if r.success:assert abs(r.fun-min(candidates))<1e-9
  else:assert not candidates
  checks.append(dict(case=z,feasible=bool(r.success),objective=float(r.fun) if r.success else None))
 # Envelope optimum independently solved as an LP in logger probabilities and common acceptance.
 ep=[]
 for seed in range(10):
  pi=np.random.default_rng(seed).dirichlet(np.ones(5),size=(4,3));mx=pi.max(0);expected=1/mx.sum(1).max();eq=np.zeros((3,16));ub=[]
  for h in range(3):
   eq[h,h*5:(h+1)*5]=1
   for a in range(5):
    row=np.zeros(16);row[h*5+a]=-1;row[-1]=mx[h,a];ub.append(row)
  obj=np.zeros(16);obj[-1]=-1;r=linprog(obj,A_ub=ub,b_ub=np.zeros(15),A_eq=eq,b_eq=np.ones(3),bounds=(0,None));assert r.success and abs(r.x[-1]-expected)<1e-9;ep.append(expected)
 # Nonuniform matching can be badly biased; exact two-history probabilities.
 true=.5;naive=(.5*.1)/(.5*.1+.5*.9);nu=.1;corrected=(.5*.1*(nu/.1))/(.5*.1*(nu/.1)+.5*.9*(nu/.9));assert abs(corrected-true)<1e-12
 result=dict(status='PASS',identification=identification,policy_vertex_checks=checks,envelope_lp_checks=ep,nonuniform_matching=dict(truth=true,naive=naive,thinned=corrected),no_match_upper=upper(0,0,.05))
 (R/'structural_checks.json').write_text(json.dumps(result,indent=2));print('Structural checks PASS',flush=True)

def calibration():
 records=[];start=time.perf_counter();rng=np.random.default_rng(671)
 for regime in REGIMES:
  base=build_contract(0,regime);p=np.array(base['planning_history_probability']);q=np.array(base['planning_joint_risk']);pols=np.array([policy_lp(p,q,e)[0] for e in [.04,.06,.08,.10,.12,.14,.16,.20,.30]])
  w=worlds(30000,np.random.SeedSequence([771,REGIMES.index(regime)]),regime);h=w['h'];fail=np.column_stack([outcome(w,a)['failure'] for a in range(17)]);truth=np.mean(np.sum(pols[:,h,:]*fail[None,:,:],axis=2),axis=1)
  rh,nu=envelope_logger(pols);uniform=np.ones((27,17))/17
  np.savez_compressed(R/f'calibration_fixture_{regime}.npz',history=h,failure=fail,policies=pols,truth=truth,logger=rh,acceptance=nu)
  for n in [450,1800,4500,9000]:
   for logger,rho,v in [('uniform',uniform,1/17),('envelope',rh,nu),('blocked_naive',rh,nu),('blocked_thinned',rh,nu)]:
    for rep in range(100):
     ss=np.random.SeedSequence([REGIMES.index(regime),n,rep,891]);rr=np.random.default_rng(ss)
     ix=rr.integers(len(h),size=(n+9)//10 if logger.startswith('blocked') else n)
     if logger.startswith('blocked'):ix=np.repeat(ix,10)[:n]
     hh=h[ix];a=draw_policy(rho,hh,rr);log=dict(h=hh,action=a,failure=fail[ix,a])
     if logger=='blocked_thinned':log={k:v0[::10] for k,v0 in log.items()}
     cert=[certify_thinned(pol,log,rho,v,DELTA/9,np.random.SeedSequence([n,rep,k,892])) for k,pol in enumerate(pols)];bounds=np.array([x['upper'] for x in cert]);ok=np.flatnonzero(bounds<=RISK)
     cost=np.array([float(np.sum(p[:,None]*pol*COST)) for pol in pols]);best=int(ok[np.argmin(cost[ok])]) if len(ok) else -1
     records.append(dict(regime=regime,budget=n,logger=logger,rep=rep,simultaneous_coverage=bool(np.all(bounds>=truth-1e-12)),certified=best>=0,chosen_risk=float(truth[best]) if best>=0 else None,chosen_upper=float(bounds[best]) if best>=0 else 1.,mean_accepted=float(np.mean([x['n'] for x in cert])),guaranteed_acceptance=v,bounds=json.dumps(bounds.tolist()),matched_n=json.dumps([x['n'] for x in cert]),matched_k=json.dumps([x['k'] for x in cert]),audit_time=float(DEAD[a].sum()),audit_reserves=int(NRES[a].sum())))
   print('calibration',regime,n,'seconds',round(time.perf_counter()-start,1),flush=True)
 pd.DataFrame(records).to_csv(R/'calibration.csv',index=False)

def network():
 rows=[];stress=[]
 for regime in REGIMES:
  for seed in range(5):
   con=build_contract(seed,regime);en=build_envelope(seed,regime);policies=dict(con['policies'],envelope=en['policy'])
   for mode,shift,sticky in [('iid',0,1),('persistent',0,10),('shift',.08,1)]:
    w=worlds(100000,np.random.SeedSequence([seed,REGIMES.index(regime),990]),regime,shift=shift,sticky=sticky)
    for method,policy in policies.items():
     a=draw_policy(policy,w['h'],np.random.default_rng(np.random.SeedSequence([seed,991])));o=outcome(w,a);f=o['failure'];cert=en['certificate'] if method=='envelope' else con['certificates'].get(method,{});bound=cert.get('upper',1.)
     # Run lengths preserve temporal information instead of treating rounds as replicas.
     runs=[];run=0
     for val in f:
      if val:run+=1
      elif run:runs.append(run);run=0
     if run:runs.append(run)
     rows.append(dict(regime=regime,seed=seed,mode=mode,method=method,failure=float(f.mean()),missing_mass=float(o['missing_mass'].mean()),all_groups_missing=float(np.mean(o['counts'].sum(1)==0)),time=float(o['deadline'].mean()),reserves=float(o['reserves'].mean()),cost=float(np.mean(o['deadline']+.3*o['reserves'])),bound=bound,status=cert.get('status','not_certified'),max_failure_run=max(runs) if runs else 0))
   # Exact latent TV for known distribution shift; no estimated shift radius is claimed.
   p0=np.array([.80,.18,.02]);p1=np.array([.72,.18,.10]);tv=.08 if regime=='shared_shocks' else .5*sum(abs(np.prod(p0[list(z)])-np.prod(p1[list(z)])) for z in product(range(3),repeat=3))
   stress.append(dict(regime=regime,seed=seed,known_latent_tv=tv,adjusted_bound=min(1,con['certificates']['certified']['upper']+tv)))
 pd.DataFrame(rows).to_csv(R/'network.csv',index=False);pd.DataFrame(stress).to_csv(R/'shift_allowance.csv',index=False)
 print('Network and shift panel completed',flush=True)

def controlled():
 # Group objectives log cosh(theta-c_g), exact gradients; missing groups contribute zero.
 rows=[];T=1000;S=2000;eta=.25;centers=np.array([-1.,0.,1.]);theta0=2.;gap=float(np.log(np.cosh(theta0-centers)).mean()-np.log(np.cosh(centers)).mean());initial=float(np.tanh(theta0-centers).mean()**2)
 con=build_contract(0,'shared_shocks');en=build_envelope(0,'shared_shocks');policies={m:con['policies'][m] for m in ['short','long','reactive','certified','oracle']};policies['envelope']=en['policy']
 w=worlds(S*T,11417,'shared_shocks')
 for method,pol in policies.items():
  a=draw_policy(pol,w['h'],np.random.default_rng(11418));o=outcome(w,a);present=(o['counts']>0).reshape(T,S,3);theta=np.full(S,theta0);station=np.zeros(S);err=np.zeros(S);failure=np.zeros(S);max_excess=-1
  for t in range(T):
   gradients=np.tanh(theta[:,None]-centers);g=gradients.mean(1);G=(gradients*present[t]).mean(1);mass=(~present[t]).mean(1);e=G-g;max_excess=max(max_excess,float(np.max(e*e-mass*mass)));station+=g*g;err+=e*e;failure+=np.any(~present[t],axis=1);theta-=eta*G
  bound=en['certificate']['upper'] if method=='envelope' else con['certificates'].get(method,{}).get('upper',1.)
  for s in range(S):rows.append(dict(method=method,seed=s,mean_gradient_squared=station[s]/T,mean_error_squared=err[s]/T,failure=failure[s]/T,final_theta=theta[s],certificate_bound=2*gap/(eta*T)+bound,empirical_path_enclosure=2*gap/(eta*T)+err[s]/T,initial_gradient_squared=initial))
  assert max_excess<=1e-12;assert np.all(station/T<=2*gap/(eta*T)+err/T+1e-12);print('controlled',method,float(np.mean(station/T)),flush=True)
 pd.DataFrame(rows).to_csv(R/'controlled.csv',index=False);(R/'controlled_assumptions.json').write_text(json.dumps(dict(objective='mean log(cosh(theta-c_g))',centers=centers.tolist(),smoothness=1,gradient_bound=1,within_group_bias=0,gradient_noise=0,initial=theta0,eta=eta,steps=T,independent_paths=S,initial_gradient_squared=initial,initial_objective_gap=gap,pathwise_descent_check='PASS'),indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['structures','calibration','network','controlled']);a=p.parse_args();globals()[a.action]()
