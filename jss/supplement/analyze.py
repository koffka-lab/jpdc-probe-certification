"""Summaries and operational sensitivity. All costs in nominal tokens unless stated."""
from experiment import *
from cases.unpack import unpack
unpack()
from scipy.stats import t as student
import pandas as pd
import time
D=np.load(O/'blocks.npz')
X=D['trace']; P0=D['parameters']
def interval(diff):
    mean=diff.mean(); r=student.ppf(.975,len(diff)-1)*diff.std(ddof=1)/np.sqrt(len(diff))
    return mean,mean-r,mean+r
def save(df,file):
    pd.DataFrame(df).to_csv(O/file,index=False,float_format='%.10g')
def nondom(C,Y):
    return [int(not any((C<=x)&(Y>=y)&((C<x)|(Y>y)))) for x,y in zip(C,Y)]
def portfolios():
    tab=[];pairs=[];front=[];sizes=[]
    for w in range(2):
      for l,b in enumerate(caps):
        for m,s in enumerate(shares):
            T=X[:,w,l,m]; A=T[:,:,:,2]; C=T[:,:,:,0]; Y=A.sum(-1); Z=C.sum(-1)
            assert np.all(Z<=S*12*b*s)
            verified=A*(P0[:,None,:,2]<=.2)
            par=nondom(Z.mean(0),Y.mean(0))
            for i,name in enumerate(names):
                z=Z[:,i]; y=Y[:,i]
                tab.append([w,b,s,name,y.mean(),y.std(ddof=1),z.mean(),np.quantile(z,.95,method='inverted_cdf'),np.sort(z)[-15:].mean(),np.mean(y==0),int((A[:,i]-verified[:,i]).sum()),int(par[i]),np.mean(T[:,i,:,1].sum(-1))])
                for k in (2,3,5):
                    mask=P0[:,:,0]==k
                    sizes.append([w,b,s,name,k,A[:,i][mask].sum(),C[:,i][mask].mean(),np.quantile(C[:,i][mask],.95),np.sort(C[:,i][mask])[-60:].mean()])
                for j,ref in enumerate(names):
                    if j==i:continue
                    dg=Y[:,i]-Y[:,j];dc=Z[:,i]-Z[:,j]
                    delta=A[:,i]-A[:,j]
                    pairs.append([w,b,s,name,ref,*interval(dg),*interval(dc),int((dg>0).sum()),int((dg==0).sum()),int((dg<0).sum()),int((delta>0).sum()),int((delta<0).sum())])
            if m==3:
                assert np.array_equal(A[:,0],A[:,3])
                assert np.array_equal(A[:,0],A[:,2])
    df=pd.DataFrame(tab,columns='warm cap share method yield_mean yield_sd mean_cost p95_cost worst5cost no_pass false_pass frontier mean_batches'.split())
    save(df,'grid.csv')
    save(pd.DataFrame(sizes,columns='warm cap share method actions qualified mean_cost p95_cost worst5cost'.split()),'by_action_count.csv')
    pairs=pd.DataFrame(pairs,columns='warm cap share method reference dy low_y high_y dc low_c high_c wins ties losses gained lost'.split())
    save(pairs,'contrasts.csv')
    # All 12 requests own a reusable prefix in the warm regime. Renewal is separate from campaign tokens.
    prefix=P0[:,:,3].sum(1)
    assert np.all(prefix==prefix[0])
    sens=[]
    for b in caps:
      for f in shares:
        z=df[(df.cap==b)&(df.share==f)].set_index(['method','warm'])
        for m in names:
            if m.startswith('direct'): continue  # fixed stratified prefixes unused in pooled evidence
            c=z.loc[m,0];w=z.loc[m,1]
            for v in (0,200,500,1000):
                rho=(c.mean_cost-w.mean_cost+v*(w.yield_mean-c.yield_mean))/prefix[0]
                for r in (0,.25,.5,.75,1):
                    cold=v*c.yield_mean-c.mean_cost
                    warm=v*w.yield_mean-w.mean_cost-r*prefix[0]
                    assert abs((rho-r)*prefix[0]-(warm-cold))<1e-8
                    sens.append([b,f,m,v,int(prefix[0]),r,rho,cold,warm,warm-cold])
    save(pd.DataFrame(sens,columns='cap share method value_per_pass prior_tokens renewal_fraction critical_fraction cold_net warm_net warm_minus_cold'.split()),'renewal.csv')
    # Supply a common conversion rate for compute as a sensitivity analysis, not a measured tariff.
    print(df.query('cap==40 and share==.5 and warm==0').to_string(index=False))
    print(pairs.query('cap==40 and share==.5 and warm==0 and method=="joint"').to_string(index=False))
def replays():
    D=pd.read_csv(P/'cases'/'observations.csv')
    F=pd.read_csv(P/'cases'/'fallback.csv')
    out=[]
    for sv in ['compression','retrieval']:
        for ctx in (0,1):
            y=D[(D.service==sv)&(D.context==ctx)].pivot(index='replicate',columns='action',values='failure').to_numpy()
            assert y.shape==(4096,3)
            w=np.array([.5,.3,.2]); c=np.ones(3,np.int32)
            mix=np.random.default_rng(78244+ctx+5*(sv=='retrieval')).choice(3,size=len(y),p=w)
            obs=y.T.copy().reshape(3,-1,S).sum(2,dtype=np.int32)
            pooled=y[np.arange(len(y)),mix].reshape(-1,S).sum(1,dtype=np.int32)
            for ticks in range(1,20):
                for B in (96,384,1536,6144):
                    l=B//(2*S)
                    T=np.stack([run(w,c,ticks/20,.025,np.full(3,-1,np.int32),obs[:,:l].copy(),pooled[:l],np.full(l,S,np.int32),1,m) for m in range(len(names))])
                    check(T)
                    for m,name in enumerate(names):
                        cost,calls,a=T[m,:,-1];assert cost==S*calls
                        out.append([sv,ctx,ticks/20,B,name,cost,a])
    detail=pd.DataFrame(out,columns='service context epsilon allowance method calls pass_context'.split())
    save(detail,'contexts.csv')
    A=detail.groupby(['service','epsilon','allowance','method'],as_index=False).agg(calls=('calls','sum'),qualified=('pass_context','min'))
    save(A,'services.csv')
    z=A.groupby(['service','allowance','method'],as_index=False).agg(calls=('calls','sum'),qualified=('qualified','sum'))
    save(z,'service_totals.csv')
    print(z.pivot(index=['service','allowance'],columns='method',values='calls').to_string())
    print(z.pivot(index=['service','allowance'],columns='method',values='qualified').to_string())
def timing():
    # Timings are incurred by the whole all-caps kernel on each individual job at cap 40.
    jobs=[]; out=[];raw=[]
    for b in range(300):
        g=np.random.default_rng(31415900+b)
        for k in g.permutation([2,3,5]*4):
            _,(w,c,e,a,pri,obs,mix,fees,idx)=instance(g,k)
            jobs.append((w,c,e,a,np.full(k,-1,np.int32),obs[:,:40].copy(),mix[:40],fees[:40],idx))
    for args in jobs:
        for m in range(len(names)): run(*args,m)
    rng=np.random.default_rng(77123)
    for r in range(7):
        for m in rng.permutation(len(names)):
            start=time.perf_counter_ns()
            for args in jobs:run(*args,m)
            raw.append((r,names[m],(time.perf_counter_ns()-start)/len(jobs)/1000))
    df=pd.DataFrame(raw,columns=['rep','method','us'])
    save(df,'timing.csv')
    us=df.groupby('method').us.median()
    base=pd.read_csv(O/'grid.csv').query('warm==0 and cap==40 and share==1').set_index('method')
    for name in names:
        for v in (0,250,500,1000):
            for per in (0,.01,.1,1.,10.):
                net=v*base.loc[name,'yield_mean']-base.loc[name,'mean_cost']-12*per*us[name]
                out.append((name,v,per,us[name],net))
    save(pd.DataFrame(out,columns='method value_per_pass tokens_per_us median_us_per_job adjusted_net'.split()),'overhead.csv')
    print(us)
if __name__=='__main__':
    portfolios();replays();timing()
