"""Explicitly exploratory selector sensitivity and stationary-block diagnostics."""
from acquisition_decision import *
from scipy.stats import binom
S=R/'acquisition'

def margins():
    rows=[]
    for ri,regime in enumerate(REGIMES):
        truth=dict(np.load(S/f'evaluation_{regime}.npz'))
        for seed in range(30):
            c=build(seed,regime);pols=np.array(c['methods']['cheap9']['candidates']);plan=dict(np.load(CON/f'{regime}_{seed}_9000_plan.npz'));p,q,_,_=table(plan);risk=np.einsum('h,kha,ha->k',p,pols,q);price=np.einsum('h,kha,a->k',p,pols,COST);pc=(float(plan['deadline'].sum()),float((plan['deadline']+.3*plan['reserves']).sum()))
            for mi,mult in enumerate([.5,.65,.8,0.]):
                good=np.flatnonzero(risk<=mult*.15+1e-12)
                j=min(good,key=lambda k:(price[k],k)) if len(good) else min(range(9),key=lambda k:(risk[k],price[k],k))
                log=stream(f'margin_{regime}_{seed}_{mi}',pols[j],[63001,ri,seed,mi],regime)
                for n in BUDGETS:
                    rr=subset(log,n);ce=bound(rr['failure'],.05/5);row=record('minimum_risk' if mult==0 else f'margin_{mult}',int(j),ce,[rr],pc,pols,truth['p'],truth['joint'],dict(regime=regime,seed=seed,budget=n,multiplier=mult),int(j) if ce[0]<=.15 else None);rows.append(row)
    pd.DataFrame(rows).to_csv(S/'margin_sensitivity.csv',index=False)
    summary=[]
    for key,f in pd.DataFrame(rows).groupby(['regime','method','budget']):
        s=f.admitted.mean();summary.append(dict(regime=key[0],method=key[1],budget=key[2],admission=s,acq_wait=f.acq_wait.mean(),cost_per_admission=f.acq_wait.mean()/s if s else np.nan,admitted_wait=f.loc[f.admitted,'eval_wait'].mean(),admitted_risk=f.loc[f.admitted,'eval_risk'].mean()))
    pd.DataFrame(summary).to_csv(S/'margin_summary.csv',index=False);print('margin sensitivity complete',len(rows),flush=True)

def maxrun(y):
    padded=np.r_[False,y,False];edges=np.flatnonzero(padded[1:]!=padded[:-1]);return int(np.max(edges[1::2]-edges[::2])) if len(edges) else 0

def transfer():
    rows=[];traces=S/'transfer';traces.mkdir(exist_ok=True)
    for ri,regime in enumerate(REGIMES):
        c=build(0,regime);plan=dict(np.load(CON/f'{regime}_0_9000_plan.npz'));p,q,_,_=table(plan);pols=np.array(c['methods']['cheap9']['candidates']);j,_,_=freeze(p,q,pols,.15)
        for seed in range(10):
            for sticky in [1,5,20]:
                w=worlds(6000,np.random.SeedSequence([63002,ri,seed,sticky]),regime,sticky=sticky)
                for pi,pol in enumerate([fixed_policies()['reactive'],pols[j]]):
                    a=draw_policy(pol,w['h'],np.random.default_rng([63003,ri,seed,sticky,pi]));o=outcome(w,a);y=o['failure'];block=y.reshape(-1,sticky).mean(1);margin=np.sqrt(np.log(2/.05)/(2*len(block)));row=dict(regime=regime,seed=seed,sticky=sticky,policy=['reactive','selected'][pi],risk=float(y.mean()),blocks=len(block),block_hoeffding_halfwidth=float(margin),max_failure_run=maxrun(y),failure_pairs=float(np.mean(y[1:]&y[:-1])),block_mean_variance=float(np.var(block,ddof=1)));rows.append(row)
                    np.savez_compressed(traces/f'{regime}_{seed}_{sticky}_{pi}.npz',history=w['h'],action=a,failure=y)
    pd.DataFrame(rows).to_csv(S/'transfer.csv',index=False);print('transfer diagnostics complete',len(rows),flush=True)

def power_grid():
    rows=[]
    for N in [150,450,1500]:
        n=np.arange(N+1)
        for K in [1,9]:
            alpha=.05/(5*K);critical=binom.ppf(alpha,n,.15).astype(int);critical-=binom.cdf(critical,n,.15)>alpha;critical[0]=-1
            for nu in [1.,.2,1/3]:
                mass=binom.pmf(n,N,nu)
                for risk in [.02,.05,.08,.10,.12,.14,.15]:
                    power=float(mass@binom.cdf(critical,n,risk));rng=np.random.default_rng([63004,N,K,int(nu*1000),int(risk*1000)]);retained=rng.binomial(N,nu,50000);fail=rng.binomial(retained,risk);emp=float(np.mean(fail<=critical[retained]));rows.append(dict(N=N,K=K,nu=nu,risk=risk,power=power,mc=emp,absolute_error=abs(power-emp)))
            for nn in [10,N//2,N]:
                kk=critical[nn]
                if kk>=0:assert upper(int(kk),int(nn),alpha)<=.15+1e-12
                if kk<nn:assert upper(int(kk+1),int(nn),alpha)>.15-1e-12
    df=pd.DataFrame(rows);assert df.absolute_error.max()<.015;df.to_csv(S/'admission_power.csv',index=False);print('power identities',len(rows),'max MC discrepancy',df.absolute_error.max(),flush=True)

if __name__=='__main__':margins();transfer();power_grid()
