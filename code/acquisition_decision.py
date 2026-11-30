"""Frozen, planning-selected direct audits and cost per successful certification.
Fresh streams; all failures retained. Evaluation never selects a policy.
"""
from revision_core import *
from scipy.stats import beta
OUT=R/'acquisition';OUT.mkdir(exist_ok=True);LOG=OUT/'logs';LOG.mkdir(exist_ok=True)
BUDGETS=[150,450,1500,4500,9000]
SUBSETS={1:[4],3:[0,4,8],9:list(range(9))}
TARGETS=[.10,.15,.20]

def freeze(p,q,pols,eps):
    risks=np.einsum('h,kha,ha->k',p,pols,q);prices=np.einsum('h,kha,a->k',p,pols,COST)
    good=np.flatnonzero(risks<=.8*eps+1e-12)
    j=min(good,key=lambda k:(prices[k],k)) if len(good) else min(range(len(pols)),key=lambda k:(risks[k],prices[k],k))
    return int(j),risks,prices

def stream(key,pol,seed,regime):
    path=LOG/(key+'.npz')
    if not path.exists():np.savez_compressed(path,**log_details(9000,np.random.SeedSequence(seed),regime,pol))
    return dict(np.load(path))

def bound(y,delta):
    n=len(y);k=int(np.sum(y));return upper(k,n,delta),n,k

def record(method,polid,cert,used,plan_cost,pols,ptrue,joint,meta,chosen=None):
    admitted=chosen is not None;cal=sum(float(x['deadline'].sum()) for x in used);cc=sum(float((x['deadline']+.3*x['reserves']).sum()) for x in used)
    pol=pols[chosen] if admitted else None
    row=dict(**meta,method=method,admitted=admitted,selected=int(chosen) if admitted else -1,preselected=polid,upper=cert[0],retained=cert[1],failures=cert[2],audit_rounds=sum(len(x['h']) for x in used),acq_wait=plan_cost[0]+cal,acq_scalar=plan_cost[1]+cc)
    row.update(eval_risk=float(np.sum(pol*joint)) if admitted else np.nan,eval_wait=float(np.sum(ptrue[:,None]*pol*DEAD)) if admitted else np.nan)
    return row

def subset(log,n):return {k:v[:n] for k,v in log.items()}

def prepare(seed,regime,K,eps):
    idx=REGIMES.index(regime);c=build(seed,regime);plan=dict(np.load(CON/f'{regime}_{seed}_9000_plan.npz'));p,q,_,_=table(plan);pols=np.array(c['methods']['cheap9']['candidates'])[SUBSETS[K]];j,risks,prices=freeze(p,q,pols,eps)
    rho,nu=cheap_logger(pols);key=f'{regime}_{seed}_k{K}'
    family=stream(key+'_family',rho,[61001,idx,seed,K,1],regime)
    direct=stream(key+f'_selected_{int(eps*100)}',pols[j],[61001,idx,seed,K,int(eps*100),2],regime)
    react=stream(f'{regime}_{seed}_reactive',fixed_policies()['reactive'],[61001,idx,seed,3],regime)
    fallback=stream(f'{regime}_{seed}_fallback',fixed_policies()['reactive'],[61001,idx,seed,4],regime)
    # One thinning coin per row and candidate; prefixes are nested.
    retained=[]
    for k,pol in enumerate(pols):
        prob=nu*pol[family['h'],family['action']]/rho[family['h'],family['action']]
        retained.append(np.random.default_rng([61001,idx,seed,K,k,5]).random(9000)<prob)
    truth=dict(np.load(OUT/f'evaluation_{regime}.npz'))
    pc=(float(plan['deadline'].sum()),float((plan['deadline']+.3*plan['reserves']).sum()))
    return dict(pols=pols,j=j,risks=risks,prices=prices,nu=nu,family=family,direct=direct,react=react,fallback=fallback,retained=retained,pc=pc,truth=truth)

def compare(d,n,eps,meta,renewals=1,allowance=0.):
    pols=d['pols'];K=len(pols);j=d['j'];threshold=eps-allowance;delta=.05/(5*renewals);truth=d['truth'];p,joint=truth['p'],truth['joint'];rows=[]
    fam=subset(d['family'],n);cert=[]
    for mask in d['retained']:cert.append(bound(fam['failure'][mask[:n]],delta/K))
    good=[k for k,x in enumerate(cert) if x[0]<=threshold];chosen=min(good,key=lambda k:(d['prices'][k],k)) if good else None
    ce=cert[chosen] if chosen is not None else min(cert)
    rows.append(record('family',j,ce,[fam],d['pc'],pols,p,joint,meta,chosen))
    direct=subset(d['direct'],n);ce=bound(direct['failure'],delta)
    rows.append(record('selected_direct',j,ce,[direct],d['pc'],pols,p,joint,meta,j if ce[0]<=threshold else None))
    react=subset(d['react'],n);ce=bound(react['failure'],delta)
    rows.append(record('reactive',-1,ce,[react],(0.,0.),[fixed_policies()['reactive']],p,joint,meta,0 if ce[0]<=threshold else None))
    ce=bound(direct['failure'],delta/2);used=[direct];fam2=list(pols)+[fixed_policies()['reactive']]
    if ce[0]<=threshold:chosen=j
    else:
        fb=subset(d['fallback'],n);used.append(fb);ce=bound(fb['failure'],delta/2);chosen=K if ce[0]<=threshold else None
    rows.append(record('selected_fallback',j,ce,used,d['pc'],fam2,p,joint,meta,chosen))
    for row in rows:row.update(nu=d['nu'],planning_risk=float(d['risks'][j]),planning_waited_cost=float(d['prices'][j]),effective_K=len(np.unique(np.round(pols.reshape(K,-1),10),axis=0)),admission_threshold=threshold,session_renewals=renewals)
    return rows

def run():
    for idx,regime in enumerate(REGIMES):
        path=OUT/f'evaluation_{regime}.npz'
        if not path.exists():
            w=worlds(200000,np.random.SeedSequence([61002,idx]),regime);p=np.bincount(w['h'],minlength=27)/len(w['h']);joint=np.zeros((27,17))
            for a in range(17):joint[:,a]=np.bincount(w['h'],weights=outcome(w,a)['failure'],minlength=27)/len(w['h'])
            np.savez_compressed(path,p=p,joint=joint)
    rows=[];session=[];design=[]
    for regime in REGIMES:
        for seed in range(30):
            for K in SUBSETS:
                for eps in TARGETS:
                    d=prepare(seed,regime,K,eps);design.append(dict(seed=seed,regime=regime,K=K,target=eps,selected=d['j'],planning_risks=d['risks'].tolist(),planning_costs=d['prices'].tolist(),nu=d['nu']))
                    for n in BUDGETS:rows+=compare(d,n,eps,dict(seed=seed,regime=regime,K=K,target=eps,budget=n))
                    if K==9 and eps==.15:
                        for renewals in [1,10,100]:
                            for allowance in [0.,.02,.05]:
                                session+=compare(d,1500,eps,dict(seed=seed,regime=regime,K=K,target=eps,budget=1500,allowance=allowance),renewals,allowance)
            print('acquisition',regime,seed,flush=True)
    pd.DataFrame(rows).to_csv(OUT/'comparisons.csv',index=False);pd.DataFrame(session).to_csv(OUT/'sessions.csv',index=False);(OUT/'frozen_choices.json').write_text(json.dumps(design,indent=2))
    summarize()

def summarize():
    df=pd.read_csv(OUT/'comparisons.csv');out=[]
    for keys,f in df.groupby(['regime','K','target','budget','method']):
        s=float(f.admitted.mean());a=float(f.acq_wait.mean());good=f[f.admitted]
        out.append(dict(zip(['regime','K','target','budget','method'],keys),admission=s,acq_wait=a,cost_per_admission=a/s if s else np.nan,admitted_wait=float(good.eval_wait.mean()) if s else np.nan,admitted_risk=float(good.eval_risk.mean()) if s else np.nan,mean_retained=float(f.retained.mean()),false_admission_estimate=int((good.eval_risk>good.admission_threshold).sum())))
    summary=pd.DataFrame(out);summary.to_csv(OUT/'summary.csv',index=False)
    # Renewal reward and exact pairwise crossing of the fitted resource lines.
    sess=pd.read_csv(OUT/'sessions.csv');reward=[];cross=[]
    for keys,f in sess.groupby(['regime','session_renewals','allowance']):
        values={}
        for method,g in f.groupby('method'):
            s=g.admitted.mean();A=g.acq_wait.mean();d=g.loc[g.admitted,'eval_wait'].mean();values[method]=(A/s if s else np.inf,d,s)
            for H in [600,6000,60000]:
                reward.append(dict(regime=keys[0],renewals=keys[1],allowance=keys[2],method=method,H=H,admission=s,expected_attempt_cost=A+s*H*d if s else A,expected_completed_rounds=s*H,cost_per_completed_round=A/(s*H)+d if s else np.inf))
        af,df,sf=values['family']
        for other in ['selected_direct','selected_fallback','reactive']:
            ao,do,so=values[other];den=do-df;num=af-ao
            cross.append(dict(regime=keys[0],renewals=keys[1],allowance=keys[2],competitor=other,family_admission=sf,other_admission=so,acquisition_difference=num,deployment_saving=den,crossing_rounds=num/den if sf and so and abs(den)>1e-12 else np.nan))
    pd.DataFrame(reward).to_csv(OUT/'renewal_reward.csv',index=False);pd.DataFrame(cross).to_csv(OUT/'crossings.csv',index=False)
    # Paired bootstrap of the primary ratio difference, with failed attempts retained.
    boot=[];base=pd.read_csv(OUT/'comparisons.csv')
    for regime in REGIMES:
        for n in BUDGETS:
            group=base[(base.regime==regime)&(base.K==9)&(base.target==.15)&(base.budget==n)]
            ff=group[group.method=='family'].sort_values('seed');dd=group[group.method=='selected_direct'].sort_values('seed')
            rng=np.random.default_rng([61003,REGIMES.index(regime),n]);draw=rng.integers(0,30,(2000,30));x=[]
            for ix in draw:
                a,b=ff.iloc[ix],dd.iloc[ix]
                if a.admitted.sum() and b.admitted.sum():x.append(a.acq_wait.sum()/a.admitted.sum()-b.acq_wait.sum()/b.admitted.sum())
            boot.append(dict(regime=regime,budget=n,defined_bootstraps=len(x),low=np.quantile(x,.025) if x else np.nan,high=np.quantile(x,.975) if x else np.nan))
    pd.DataFrame(boot).to_csv(OUT/'paired_bootstrap.csv',index=False)
    crossings=[]
    for regime in REGIMES:
        group=base[(base.regime==regime)&(base.K==9)&(base.target==.15)&(base.budget==1500)]
        f=group[group.method=='family'].sort_values('seed');d=group[group.method=='reactive'].sort_values('seed');rng=np.random.default_rng([61004,REGIMES.index(regime)]);idx=rng.integers(0,30,(2000,30));af=f.acq_wait.to_numpy()[idx].mean(1);ad=d.acq_wait.to_numpy()[idx].mean(1);sf=f.admitted.to_numpy()[idx].mean(1);sd=d.admitted.to_numpy()[idx].mean(1);df=np.nanmean(f.eval_wait.to_numpy()[idx],axis=1);dd=np.nanmean(d.eval_wait.to_numpy()[idx],axis=1);good=(sf>0)&(sd>0);num=af/sf-ad/sd;den=dd-df;valid=good&(num>0)&(den>0);cross=num[valid]/den[valid]
        crossings.append(dict(regime=regime,quantity='crossing_rounds',H=0,defined=int(valid.sum()),low=float(np.quantile(cross,.025)),high=float(np.quantile(cross,.975))))
        for H in [600,6000,60000]:
            diff=(num/H-den)[good];crossings.append(dict(regime=regime,quantity='family_minus_reactive_cost_per_round',H=H,defined=int(good.sum()),low=float(np.quantile(diff,.025)),high=float(np.quantile(diff,.975))))
    pd.DataFrame(crossings).to_csv(OUT/'crossings_bootstrap.csv',index=False)
    print(summary[(summary.K==9)&(summary.target==.15)].to_string(index=False),flush=True)

if __name__=='__main__':
    import sys
    summarize() if '--analysis' in sys.argv else run()
