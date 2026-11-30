"""Frozen independent contracts, fixed-sample confirmation and equal-resource allocation."""
from revision_core import *
from scipy.stats import binom
import hashlib

OUT=R/'confirmation'; OUT.mkdir(exist_ok=True)
LOG=OUT/'logs'; LOG.mkdir(exist_ok=True)
METHODS=['family','direct50','direct65','direct80','minimum','reactive','fallback65']
PLANS=[600,1800,3600]; CAPS=[12000,30000]; NSEEDS=60
EVAL_N=300000; RISK_HALF=float(np.sqrt(np.log(2*10/.05)/(2*EVAL_N)))

def save_log(path,log,n=None):
    n=len(log['h']) if n is None else n
    np.savez_compressed(path,h=log['h'][:n].astype('uint8'),action=log['action'][:n].astype('uint8'),
                        failure=log['failure'][:n].astype(bool),counts=log['counts'][:n].astype('uint8'))

def load_log(path):
    d=dict(np.load(path));d['deadline']=DEAD[d['action']];d['reserves']=NRES[d['action']];return d

def select(p,q,pols,mult):
    risk=np.einsum('h,kha,ha->k',p,pols,q);cost=np.einsum('h,kha,a->k',p,pols,COST)
    good=np.flatnonzero(risk<=mult*.15+1e-12) if mult is not None else []
    j=min(good,key=lambda k:(cost[k],k)) if len(good) else min(range(len(pols)),key=lambda k:(risk[k],cost[k],k))
    return int(j),risk,cost

def bounded_n(log,budget):
    """Predictable full-batch launch; cost stopping is protected at all batch endpoints."""
    cum=np.r_[0.,np.cumsum(log['deadline'])];n=0
    while n+100<len(cum) and budget-cum[n]>=400-1e-10:n+=100
    return n,float(cum[n])

def bounded_planning(log,requested,budget):
    """Launch each planning round only if its worst-case cost (4) fits.

    Logs are potential streams shared by the allocation comparisons. Only the
    returned prefix is acquired and charged; unseen suffixes cannot fit a policy.
    """
    n=0;cost=0.
    while n<requested and n<len(log['deadline']) and budget-cost>=4:
        cost+=float(log['deadline'][n]);n+=1
    return n,cost,n==requested

def planning_rejection(seed,regime,nplan,cap,method,n,cost):
    """Terminal non-admission: no policy fit, audit or reactive fallback."""
    assert method!='reactive' and n<nplan and 0<=cost<=cap
    return dict(seed=seed,regime=regime,mode='allocation',nplan=nplan,cap=cap,method=method,
        admitted=False,preselected=-1,selected=-1,first_admitted=False,planning_n=n,
        plan_wait=cost,first_wait=0.,fallback_wait=0.,acquisition=cost,first_n=0,
        fallback_n=0,retained=0,failures=0,upper=1.,
        alpha=.05/(cap//100)/(9 if method=='family' else 2 if method=='fallback65' else 1),
        nu=None,risk=None,wait=None,preselected_risk=None,diagnosis='planning_incomplete',
        unused=cap-cost,certificates=[])

def cert(y,n,alpha,mask=None):
    v=y[:n] if mask is None else y[:n][mask[:n]]
    k=int(v.sum());nn=len(v)
    return dict(n=nn,k=k,upper=upper(k,nn,alpha),alpha=alpha)

def evals(pols,truth):
    return np.einsum('kha,ha->k',pols,truth['joint']),np.einsum('h,kha,a->k',truth['p'],pols,DEAD)

def execute(seed,regime):
    target=OUT/f'contract_{regime}_{seed}.json'
    if target.exists():return
    ri=REGIMES.index(regime);key=f'{regime}_{seed}'
    plan=log_details(9000,np.random.SeedSequence([74000,ri,seed,0]),regime,np.full((27,17),1/17))
    save_log(LOG/f'{key}_planning.npz',plan)
    truth=dict(np.load(OUT/f'evaluation_{regime}.npz'));react=fixed_policies()['reactive'];rows=[];designs={}
    # Independent confirmation and allocation audit streams. Reactive is shared across planning sizes.
    reactlogs={}
    for mode,nn,tag in [('fixed',1500,1),('allocation',30000,2)]:
        reactlogs[mode]=log_details(nn,np.random.SeedSequence([74001,ri,seed,tag]),regime,react)
    react_saved={m:0 for m in reactlogs}
    for nplan in PLANS+[9000]:
        mode='fixed' if nplan==9000 else 'allocation';nn=1500 if mode=='fixed' else 30000
        planning_runs={cap:bounded_planning(plan,nplan,cap) for cap in CAPS} if mode=='allocation' else {}
        # No workflow may use a design unless its full planning prefix fits.
        sources={};masks={};maxused={}
        rr,rw=evals(np.array([react]),truth)
        can_fit=mode=='fixed' or any(run[2] for run in planning_runs.values())
        if can_fit:
            pl={k:v[:nplan] for k,v in plan.items()};p,q,_,_=table(pl)
            pols=np.array([policy_lp(p,q,e)[0] for e in EPS]);rho,nu=cheap_logger(pols)
            choices={};prices=None
            for name,mult in [('direct50',.5),('direct65',.65),('direct80',.8),('minimum',None)]:
                choices[name],risks,prices=select(p,q,pols,mult)
            tr,tw=evals(pols,truth);rr,rw=evals(np.array([react]),truth)
            designs[str(nplan)]=dict(policies=pols.tolist(),rho=rho.tolist(),nu=nu,choices=choices,
                planning_risk=risks.tolist(),planning_cost=prices.tolist(),evaluation_risk=tr.tolist(),evaluation_wait=tw.tolist())
            sources={};masks={};maxused={}
            for mi,name in enumerate(['family','direct50','direct65','direct80','minimum','fallback_reactive']):
                policy=rho if name=='family' else react if name=='fallback_reactive' else pols[choices[name]]
                sources[name]=log_details(nn,np.random.SeedSequence([74002,ri,seed,nplan,mi]),regime,policy);maxused[name]=0
            fam=sources['family']
            for k,pol in enumerate(pols):
                prob=nu*pol[fam['h'],fam['action']]/rho[fam['h'],fam['action']]
                masks[k]=np.random.default_rng([74003,ri,seed,nplan,k]).random(nn)<prob
        for cap in ([0] if mode=='fixed' else CAPS):
            pc=float(pl['deadline'].sum()) if mode=='fixed' else planning_runs[cap][1];maxprefix=1 if mode=='fixed' else cap//100
            alpha=.05/maxprefix
            for method in METHODS:
                if mode=='allocation' and method!='reactive' and not planning_runs[cap][2]:
                    pn,paid,_=planning_runs[cap]
                    rows.append(planning_rejection(seed,regime,nplan,cap,method,pn,paid));continue
                planning=0. if method=='reactive' else pc;available=np.inf if mode=='fixed' else cap-planning
                source='direct65' if method=='fallback65' else method
                log=reactlogs[mode] if method=='reactive' else sources[source]
                stagebudget=available/2 if method=='fallback65' else available
                n,cost=(nn,float(log['deadline'].sum())) if mode=='fixed' else bounded_n(log,stagebudget)
                if method=='reactive':react_saved[mode]=max(react_saved[mode],n)
                else:maxused[source]=max(maxused[source],n)
                al=alpha/(9 if method=='family' else 2 if method=='fallback65' else 1)
                certificates=[cert(log['failure'],n,al,masks[k]) for k in range(9)] if method=='family' else [cert(log['failure'],n,al)]
                if method=='family':
                    good=[k for k,c in enumerate(certificates) if c['upper']<=.15]
                    chosen=min(good,key=lambda k:(prices[k],k)) if good else -1
                    chosen_cert=certificates[chosen] if chosen>=0 else min(certificates,key=lambda c:c['upper'])
                    selected_risk=float(tr[chosen]) if chosen>=0 else None;selected_wait=float(tw[chosen]) if chosen>=0 else None
                    pre=-1;pr=float(tr.min())
                else:
                    pre=9 if method=='reactive' else choices[source];chosen=pre if certificates[0]['upper']<=.15 else -1
                    chosen_cert=certificates[0];pr=float(rr[0] if method=='reactive' else tr[pre])
                    selected_risk=pr if chosen>=0 else None;selected_wait=float(rw[0] if method=='reactive' else tw[pre]) if chosen>=0 else None
                first_admitted=chosen>=0;fbn=0;fbcost=0.
                if method=='fallback65' and chosen<0:
                    fb=sources['fallback_reactive'];fbn,fbcost=(nn,float(fb['deadline'].sum())) if mode=='fixed' else bounded_n(fb,available-cost)
                    maxused['fallback_reactive']=max(maxused['fallback_reactive'],fbn)
                    second=cert(fb['failure'],fbn,al);certificates.append(second);chosen_cert=second
                    if second['upper']<=.15:chosen=9;selected_risk=float(rr[0]);selected_wait=float(rw[0])
                if chosen>=0:diagnosis='admitted'
                elif pr-RISK_HALF>.15:diagnosis='excessive_risk'
                elif pr+RISK_HALF<=.15:diagnosis='within_target_not_admitted'
                else:diagnosis='risk_unresolved'
                row=dict(seed=seed,regime=regime,mode=mode,nplan=nplan,cap=cap,method=method,admitted=chosen>=0,
                    preselected=pre,selected=chosen,first_admitted=first_admitted,plan_wait=planning,first_wait=cost,fallback_wait=fbcost,
                    acquisition=planning+cost+fbcost,first_n=n,fallback_n=fbn,retained=chosen_cert['n'],failures=chosen_cert['k'],
                    upper=chosen_cert['upper'],alpha=al,nu=nu if method=='family' else 1.,risk=selected_risk,wait=selected_wait,
                    preselected_risk=pr,diagnosis=diagnosis,unused=0. if mode=='fixed' else cap-planning-cost-fbcost,certificates=certificates)
                assert mode=='fixed' or row['unused']>=-1e-8
                rows.append(row)
        for name,log in sources.items():save_log(LOG/f'{key}_p{nplan}_{name}.npz',log,maxused[name])
        if masks:np.savez_compressed(LOG/f'{key}_p{nplan}_thinning.npz',**{f'k{k}':v[:maxused['family']] for k,v in masks.items()})
    for mode,log in reactlogs.items():save_log(LOG/f'{key}_{mode}_reactive.npz',log,react_saved[mode])
    target.write_text(json.dumps(dict(seed=seed,regime=regime,designs=designs,rows=rows),indent=2))
    print(regime,seed,'completed',len(rows),flush=True)

def run():
    for ri,regime in enumerate(REGIMES):
        path=OUT/f'evaluation_{regime}.npz'
        if not path.exists():
            w=worlds(EVAL_N,np.random.SeedSequence([74004,ri]),regime);p=np.bincount(w['h'],minlength=27)/EVAL_N;joint=np.zeros((27,17))
            for a in range(17):joint[:,a]=np.bincount(w['h'],weights=outcome(w,a)['failure'],minlength=27)/EVAL_N
            np.savez_compressed(path,p=p,joint=joint,n=EVAL_N,risk_halfwidth=RISK_HALF)
        for seed in range(1000,1000+NSEEDS):execute(seed,regime)
    collect()

def collect():
    records=[]
    for path in sorted(OUT.glob('contract_*.json')):
        for row in json.loads(path.read_text())['rows']:
            row.pop('certificates');records.append(row)
    pd.DataFrame(records).to_csv(OUT/'comparisons.csv',index=False)

if __name__=='__main__':
    import sys
    collect() if '--analysis' in sys.argv else run()
