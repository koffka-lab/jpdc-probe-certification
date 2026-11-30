"""Exploratory reserve-price sensitivity with a fresh, family-adjusted audit."""
import numpy as np,pandas as pd,json
from outage_core import *
prices=[0.,.1,.3,1.,3.];budgets=[.04,.06,.08,.10,.12,.14,.16,.20,.30];out=R/'tradeoffs';out.mkdir(exist_ok=True);rows=[]
for regime in REGIMES:
 for seed in range(5):
  path=out/f'{regime}_{seed}.json'
  if path.exists():rows.extend(json.loads(path.read_text())['selected']);continue
  c=build_contract(seed,regime);p=np.array(c['planning_history_probability']);q=np.array(c['planning_joint_risk']);pols=[];metadata=[]
  for price in prices:
   for b in budgets:
    pol,info=policy_lp(p,q,b,cost=DEAD+price*NRES);pols.append(pol);metadata.append(dict(price=price,budget=b,**info))
  rho,nu=envelope_logger(pols);log=log_with_rho(9000,np.random.SeedSequence([seed,REGIMES.index(regime),771]),regime,rho);certs=[certify_thinned(pol,log,rho,nu,DELTA/45,np.random.SeedSequence([seed,k,772])) for k,pol in enumerate(pols)]
  w=worlds(100000,np.random.SeedSequence([seed,REGIMES.index(regime),773]),regime);rr=[];polchosen=[]
  for j,price in enumerate(prices):
   ok=[k for k in range(j*9,(j+1)*9) if certs[k]['upper']<=RISK]
   if ok:best=min(ok,key=lambda k:metadata[k]['cost']);pol=pols[best];bound=certs[best]['upper'];status='certified'
   else:best=None;pol=deterministic(np.where(COVERED,0,ACTIONS.index((4.,7))));bound=1.;status='uncertified_fallback'
   a=draw_policy(pol,w['h'],np.random.default_rng([seed,774]));o=outcome(w,a);polchosen.append(pol)
   rr.append(dict(regime=regime,seed=seed,price=price,risk=float(o['failure'].mean()),time=float(o['deadline'].mean()),reserves=float(o['reserves'].mean()),bound=bound,status=status,index=best,acceptance=nu,audit_wait=float(log['deadline'].sum()),audit_invitations=int((6+log['reserves']).sum())))
  base=polchosen[2]
  for row,pol in zip(rr,polchosen):row['history_weighted_policy_difference']=float(np.sum(p[:,None]*np.abs(pol-base))/2)
  np.savez_compressed(out/f'{regime}_{seed}_audit.npz',**log);path.write_text(json.dumps(dict(selected=rr,candidates=[x.tolist() for x in pols],metadata=metadata,certificates=certs,logger=rho.tolist(),family_delta=DELTA,family_size=45,selected_policies=[x.tolist() for x in polchosen]),indent=2));rows.extend(rr)
d=pd.DataFrame(rows);d.to_csv(R/'reserve_price_tradeoff.csv',index=False);s=d.groupby(['regime','price'])[['risk','time','reserves','bound','history_weighted_policy_difference']].mean();s.to_csv(R/'reserve_price_summary.csv');lines=[]
for (regime,price),x in s.iterrows():lines.append(f"{'Independent' if regime=='independent_groups' else 'Shared'} & {price:g} & {100*x.risk:.2f} & {x.time:.3f} & {x.reserves:.3f} & {100*x.history_weighted_policy_difference:.1f} "+r'\\')
(ROOT/'manuscript/tables/prices.tex').write_text('\n'.join(lines)+'\n');print(s.to_string());print(d.groupby(['regime','status']).size().to_string())
from scipy.stats import t as student
pairs=[]
for regime,g in d.groupby('regime'):
 for metric in ['risk','time','reserves']:
  z=g.pivot(index='seed',columns='price',values=metric);v=z[3.]-z[.3];m=float(v.mean());h=float(student.ppf(.975,4)*v.std(ddof=1)/np.sqrt(5));pairs.append(dict(regime=regime,metric=metric,mean_change=m,lower=m-h,upper=m+h))
pd.DataFrame(pairs).to_csv(R/'reserve_price_paired_intervals.csv',index=False)
# Recompute all 450 confidence limits from counts, independently of selection.
for path in out.glob('*.json'):
 rec=json.loads(path.read_text())
 for c in rec['certificates']:assert np.isclose(c['upper'],upper(c['k'],c['n'],DELTA/45))
