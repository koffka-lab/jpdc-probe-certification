"""Post-primary sensitivity: same adaptive selector with a budget-aware marginal comparison."""
from experiment import *
from analyze import interval,replays
import pandas as pd
from cases.unpack import unpack
import time
def block2(b):
    rng=np.random.default_rng(31415900+b)
    X=np.zeros((2,3,4,12,4),np.int16)
    for t,k in enumerate(rng.permutation([2,3,5]*4)):
        _,data=instance(rng,k)
        for warm in [0,1]:
            args=list(data)
            if not warm: args[4]=np.full(k,-1,np.int32)
            m=run(*args,9);j=run(*args,5);a=run(*args,8)
            assert np.array_equal(j[2],m[2]) and np.array_equal(m[2],a[2])
            assert np.all(j[0]<=m[0]) and np.all(m[0]<=a[0])
            for ci,cap in enumerate(caps):
                for qi,share in enumerate(shares):
                    left=int(12*S*cap*share)-X[warm,ci,qi,:t,0].sum()
                    limit=min(left,cap*S);assert limit>=0
                    X[warm,ci,qi,t,:3]=m[:,limit]
                    X[warm,ci,qi,t,3]=limit
    return X
def service():
    obs=pd.read_csv(P/'cases'/'observations.csv')
    out=[]
    for sv in ('compression','retrieval'):
        for ctx in (0,1):
            y=obs[(obs.service==sv)&(obs.context==ctx)].pivot(index='replicate',columns='action',values='failure').to_numpy()
            batches=y.T.copy().reshape(3,-1,S).sum(2,dtype=np.int32)
            for tick in range(1,20):
                for B in (96,384,1536,6144):
                    l=B//(2*S)
                    args=(np.array([.5,.3,.2]),np.ones(3,np.int32),tick/20,.025,np.full(3,-1,np.int32),batches[:,:l].copy(),np.zeros(l,np.int32),np.full(l,S,np.int32),1)
                    a=run(*args,9);j=run(*args,5)
                    assert np.array_equal(a[2],j[2]) and np.all(j[0]<=a[0])
                    out.append([sv,ctx,tick/20,B,a[0,-1],j[0,-1],a[2,-1]])
    d=pd.DataFrame(out,columns='service context risk allowance marginal_calls joint_calls pass_context'.split())
    d.to_csv(O/'adaptive_services.csv',index=False);print(d[['marginal_calls','joint_calls']].sum())
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=int(os.getenv('JSS_PROCESSES','5'))) as ex:
        M=np.stack(list(ex.map(block2,range(300),chunksize=3)))
    np.savez_compressed(O/'adaptive.npz',trace=M)
    D=np.load(O/'blocks.npz');J=D['trace'][:,:,:,:,5]
    res=[]
    for w in [0,1]:
        for c,b in enumerate(caps):
            for t,s in enumerate(shares):
                a=M[:,w,c,t];j=J[:,w,c,t]
                x=a[:,:,2].sum(-1);y=j[:,:,2].sum(-1)
                z=a[:,:,0].sum(-1);v=j[:,:,0].sum(-1)
                errs=int((a[:,:,2]*(D['parameters'][:,:,2]>.2)).sum())
                res.append([w,b,s,x.mean(),y.mean(),*interval(y-x),z.mean(),v.mean(),*interval(v-z),(y>x).sum(),(y<x).sum(),errs])
    df=pd.DataFrame(res,columns='warm cap share marginal_yield joint_yield delta_y lo hi marginal_tokens joint_tokens delta_cost cost_lo cost_hi wins losses marginal_false'.split())
    df.to_csv(O/'adaptive.csv',index=False,float_format='%.10g')
    print(df.query('warm==0 and cap==40').to_string(index=False))
    service()
