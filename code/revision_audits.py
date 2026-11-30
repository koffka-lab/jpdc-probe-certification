"""Independent audit contracts, budget-matched admissions and logger verification."""
from revision_core import *
from scipy.optimize import linprog

def run():
 rows=[];budgets=[];checks=[]
 for regime in REGIMES:
  w=worlds(250000,np.random.SeedSequence([88371,REGIMES.index(regime)]),regime);p=np.bincount(w['h'],minlength=27)/len(w['h']);joint=np.zeros((27,17));cnt=np.zeros_like(joint);m2=np.zeros_like(joint)
  for a in range(17):
   o=outcome(w,a);joint[:,a]=np.bincount(w['h'],weights=o['failure'],minlength=27)/len(w['h']);cnt[:,a]=np.bincount(w['h'],weights=o['counts'].sum(1),minlength=27)/len(w['h']);m2[:,a]=np.bincount(w['h'],weights=o['missing_mass']**2,minlength=27)/len(w['h'])
  np.savez_compressed(V/f'fresh_truth_{regime}.npz',p=p,joint=joint,count=cnt,mass2=m2)
  for seed in range(30):
   c=build(seed,regime);pp=np.array(c['planning_probability']);pols=np.array(c['methods']['cheap9']['candidates']);rho,nu=cheap_logger(pols);norm,_=envelope_logger(pols);m=pols.max(0);z=m.sum(1);c0=float(pp@np.min(np.broadcast_to(COST,m.shape),axis=1));slope=float(np.sum(pp[:,None]*m*(COST-COST.min())))
   best=float(np.sum(pp[:,None]*rho*COST));old=float(np.sum(pp[:,None]*norm*COST));checks.append(dict(seed=seed,regime=regime,nu=nu,normalized_cost=old,cheap_cost=best,reduction=1-best/old,c0=c0,slope=slope))
   # Independently solve each history's residual-allocation LP.
   for h in range(27):
    lp=linprog(COST,A_eq=np.ones((1,17)),b_eq=[1.],bounds=[(nu*m[h,a],None) for a in range(17)],method='highs');assert lp.success and abs(lp.fun-rho[h]@COST)<1e-8
   for rate in np.linspace(nu/10,nu,10):
    rr,_=cheap_logger(pols,rate);cc=float(np.sum(pp[:,None]*rr*COST));assert abs(cc-(c0+rate*slope))<1e-9;assert cc/rate+1e-9>=best/nu
   for j,method in enumerate(METHODS2):
    x=c['methods'][method];pol=np.array(x['policy']);r=float(np.sum(pol*joint));mm=float(np.sum(pol*m2));received=float(np.sum(pol*cnt));row=dict(seed=seed,regime=regime,method=method,admitted=x['admitted'],upper=x['upper'],fresh_risk=r,fresh_mass2=mm,fresh_received=received,fresh_time=float(np.sum(p[:,None]*pol*DEAD)),fresh_invitations=float(np.sum(p[:,None]*pol*(6+NRES))),nu=x['acceptance'],retained=x['certificate']['n'],K=x['K'],mc_epsilon=float(np.sqrt(np.log(2*660/.001)/(2*len(w['h'])))),**{'acq_'+k:v for k,v in x['acquisition'].items()},**{'cal_'+k:v for k,v in x['calibration'].items()});rows.append(row)
    log=dict(np.load(CON/f'{regime}_{seed}_9000_{method}_audit.npz'));K=x['K'];policies=np.array(x['candidates'])
    for n in [150,450,1500,4500,9000]:
     if x['logger'] is None:
      idx=np.concatenate([np.flatnonzero(log['candidate']==k)[:n//K+(k<n%K)] for k in range(K)]);part={k:v[idx] for k,v in log.items()};cert=[direct_cert(pol,{k:v[part['candidate']==i] for k,v in part.items()},DELTA/(5*K)) for i,pol in enumerate(policies)]
     else:
      part={k:v[:n] for k,v in log.items()};cert=[certify_thinned(pol,part,np.array(x['logger']),x['acceptance'],DELTA/(5*K),np.random.SeedSequence([seed,REGIMES.index(regime),4901,j,k])) for k,pol in enumerate(policies)]
     good=[k for k,q in enumerate(cert) if q['upper']<=RISK];nom=[float(np.sum(pp[:,None]*pol*COST)) for pol in policies];chosen=min(good,key=lambda k:nom[k]) if good else None;co=costs(part);co={k:co[k]+x['planning'][k] for k in co};budgets.append(dict(seed=seed,regime=regime,method=method,budget=n,admitted=bool(good),upper=cert[chosen]['upper'] if good else 1.,fresh_risk=float(np.sum(policies[chosen]*joint)) if good else np.nan,fresh_time=float(np.sum(p[:,None]*policies[chosen]*DEAD)) if good else np.nan,selected=chosen,**{'acq_'+k:v for k,v in co.items()}))
   print('audit evaluation',regime,seed,flush=True)
 pd.DataFrame(rows).to_csv(V/'audit_evaluation.csv',index=False);pd.DataFrame(checks).to_csv(V/'logger_optimality.csv',index=False);pd.DataFrame(budgets).to_csv(V/'audit_budgets.csv',index=False)
 (V/'logger_checks.json').write_text(json.dumps(dict(contracts=60,history_linear_programs=1620,rate_grid_checks=600,all_passed=True,truth_worlds_per_regime=250000,truth_seed_namespace=88371),indent=2))
if __name__=='__main__':run()
