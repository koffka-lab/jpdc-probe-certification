"""Reported costs are means per investigation unless otherwise stated."""
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import t
from evaluate import indices,population,W,names
P=Path(__file__).resolve().parent
def ci(x):
    x=np.asarray(x);m=x.mean();r=t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
    return m,m-r,m+r
def save(rows,name):
    pd.DataFrame(rows).to_csv(P/name,float_format='%.12g',index=False)
def main():
    pop=population()
    risks=pop.mean(axis=2)
    mix=risks@W
    unsafe=(risks.max(axis=1)>.25)|(mix>.15)
    assert np.array_equal(unsafe,np.tile(np.arange(8)<4,4))
    assert len(np.unique(pop,axis=0))==8
    assert np.all(mix<=.15)
    scan=[]
    for j in range(32):
        scan.append(dict(build=j//8,mask=j%8,**dict(zip('ABC',risks[j])),weighted=mix[j],bad=int(unsafe[j])))
    save(scan,'risk.csv')
    data=[];diff=[];detail=[];tim=[]
    times=np.concatenate([np.load(P/f'time_{i}.npz')['ns'] for i in range(4)],axis=0)
    idx,_=indices()
    controller=pd.read_csv(P/'controller.csv').groupby('method')['us_per_candidate'].median()
    for cap in [24,48,96]:
        obj=np.load(P/f'trace_{cap}.npz')
        z=obj['trace'].astype(np.int32); assert z.shape==(256,32,9,5)
        assert list(obj['names'])==names
        assert all(np.array_equal(z[:,:8],z[:,i:i+8]) for i in (8,16,24))
        cost=z[:,:,:,0];passes=z[:,:,:,1]
        # Quantities in the table cover the full version × layout panel.
        # Duplicated binary outcomes across versions never inflate the inferential sample.
        for i,name in enumerate(names):
            c=cost[:,:,i];q=passes[:,:,i]
            a=q.mean(1);m=c.mean(1)
            aa,lo,hi=ci(a)
            dom=any(((cost[:,:,j].mean()<=c.mean()) and (passes[:,:,j].mean()>=q.mean())) and
                    (cost[:,:,j].mean()<c.mean() or passes[:,:,j].mean()>q.mean()) for j in [0,1,2,3,4,6,7])
            data.append(dict(cap=cap,method=name,mean_calls=m.mean(),total_calls=c.sum(),
                p95=np.quantile(c,.95,method='inverted_cdf'),tail=np.sort(c.ravel())[-int(np.ceil(c.size*.05)):].mean(),
                qualifications=q.sum(),rate=aa,lower=lo,upper=hi,local_mismatch=q[:,unsafe].sum(),
                frontier=int(not dom) if i in (0,1,2,3,4,6,7) else -1))
        for j in range(8):
            f=obj['locked'][j]
            ba,bb=np.unravel_index(f.argmax(),f.shape)
            detail.append(dict(cap=cap,mask=j,best_locked=f.max(),bestA=ba,bestB=bb,bestC=cap-ba-bb,
                               hindsight=obj['hindsight'][:,j].sum(),**{n:int(passes[:,j,i].sum()) for i,n in enumerate(names)},
                               saved=np.mean(cost[:,j,1]-cost[:,j,2])))
        for j in [0,1,3,4,5,6,7,8]:
            d=cost[:,:,j]-cost[:,:,2];u=passes[:,:,2]-passes[:,:,j]
            v,lo,hi=ci(d.mean(1));a,al,ah=ci(u.mean(1))
            diff.append(dict(cap=cap,comparison=names[j],calls_saved=v,lo=lo,hi=hi,rate_change=a,
                             rate_lo=al,rate_hi=ah,gained=(u>0).sum(),lost=(u<0).sum(),cheaper=(d>0).sum(),dearer=(d<0).sum()))
        if cap==48:
            # Charge the same observed calls when a policy selects their prefixes.
            ns=np.zeros(cost.shape,dtype='int64')
            for j in range(32):
                for k in range(3):
                    ordered=times[j,k][idx[:,k,:768]]
                    totals=np.pad(ordered.cumsum(axis=1),((0,0),(1,0)))
                    ns[:,j,:]+=totals[np.arange(len(z))[:,None],z[:,j,:,2+k]]
            for i,n in enumerate(names):
                mu=ns[:,:,i].mean()/1000
                tim.append(dict(method=n,query_us=mu,controller_us=controller[n],combined_us=mu+controller[n]))
    save(data,'summary.csv');save(diff,'differences.csv');save(detail,'layouts.csv');save(tim,'time_summary.csv')
    print('Computed 27 policy summaries, 24 matched contrasts and 24 layout records.')
if __name__=='__main__':main()
