"""Causal replay of a hard waiting-budget acquisition rule.
A new round starts only if four normalized units remain. No future record is
consulted to choose the stopping point. Finite-horizon simultaneous bounds
cover all 9,000 possible calibration prefixes and all candidate policies.
"""
from revision_core import *

def count_under_cap(deadline,cap):
 if cap<4:return 0
 return min(len(deadline),1+int(np.searchsorted(np.cumsum(deadline),cap-4,side='right')))

def run():
 dest=V/'hard_budget.csv'
 if dest.exists():return
 rows=[]
 for regime in REGIMES:
  truth=np.load(V/f'fresh_truth_{regime}.npz');joint=truth['joint'];ptrue=truth['p']
  for seed in range(30):
   c=build(seed,regime);p=np.array(c['planning_probability']);plan=dict(np.load(CON/f'{regime}_{seed}_9000_plan.npz'));idx=REGIMES.index(regime)
   for j,method in enumerate(METHODS2):
    x=c['methods'][method];log=dict(np.load(CON/f'{regime}_{seed}_9000_{method}_audit.npz'));K=x['K'];pols=np.array(x['candidates']);needsplan=x['planning']['rounds']>0
    if x['logger'] is None:
     per=[np.flatnonzero(log['candidate']==k) for k in range(K)];order=np.array([z[t] for t in range(max(map(len,per))) for z in per if t<len(z)]);log={k:v[order] for k,v in log.items()};masks=[log['candidate']==k for k in range(K)]
    else:
     rho=np.array(x['logger']);masks=[np.random.default_rng(np.random.SeedSequence([seed,idx,1703,j,k])).random(9000)<np.minimum(1,x['acceptance']*pol[log['h'],log['action']]/rho[log['h'],log['action']]) for k,pol in enumerate(pols)]
    for cap in [1000,5000,10000,20000,30000,32000,35000,40000,60000]:
     np0=count_under_cap(plan['deadline'],cap) if needsplan else 0;pt=float(plan['deadline'][:np0].sum());complete=not needsplan or np0==9000;n=count_under_cap(log['deadline'],cap-pt) if complete else 0;ct=float(log['deadline'][:n].sum());assert pt+ct<=cap+1e-10
     cert=[]
     for k,mask in enumerate(masks):
      take=mask[:n];nn=int(take.sum());kk=int(log['failure'][:n][take].sum());cert.append(dict(n=nn,k=kk,upper=upper(kk,nn,DELTA/(K*9000))))
     good=[k for k,q in enumerate(cert) if q['upper']<=RISK] if complete else [];cost=[]
     for k,pol in enumerate(pols):
      if needsplan:cost.append(float(np.sum(p[:,None]*pol*COST)))
      else:
       take=masks[k][:n];cost.append(float(np.mean(log['deadline'][:n][take]+.3*log['reserves'][:n][take])) if take.any() else np.inf)
     chosen=min(good,key=lambda k:cost[k]) if good else None;cc=cert[chosen] if good else dict(n=0,k=0,upper=1.)
     rows.append(dict(regime=regime,seed=seed,method=method,waiting_cap=cap,planning_rounds=np0,calibration_rounds=n,spent_waiting=pt+ct,admitted=bool(good),status='certified' if good else 'no_admission' if complete else 'planning_incomplete',selected=chosen,retained=cc['n'],failures=cc['k'],upper=cc['upper'],delta_per_bound=DELTA/(K*9000),fresh_risk=float(np.sum(pols[chosen]*joint)) if good else np.nan,fresh_time=float(np.sum(ptrue[:,None]*pols[chosen]*DEAD)) if good else np.nan))
 pd.DataFrame(rows).to_csv(dest,index=False);(V/'hard_budget_protocol.json').write_text(json.dumps(dict(cap_guard=4,maximum_calibration_prefixes=9000,delta=DELTA,scope='Causal recorded-stream replay, not a new physical budget experiment. Planning must finish before its candidates can be used; failed/incomplete acquisition is charged. Simultaneous bounds protect every possible calibration stopping prefix.'),indent=2));print('Hard-budget acquisition replays',len(rows),flush=True)
if __name__=='__main__':run()
