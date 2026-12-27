"""Per-proposal paired streams and residual-cap runs for PLAN.md."""
from pathlib import Path
import ctypes as ct,sys,subprocess,tempfile
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.stats import t
P=Path(__file__).resolve().parent
sys.path.insert(1,str(P.parent/'releases'))
from evaluate import population,indices
METHODS=['direct','switch','pilot','interleave','price']
BUDGETS=[3072,6144,12288]
@lru_cache(None)
def data(case):
    if case=='sql':return population()[:8].astype('u1')
    assert case=='webp'
    with np.load(P/'profiles.npz') as x:return x['fail'].astype('u1')
def eligible(case):
    counts=data(case).sum(-1).astype(np.int64)
    M=data(case).shape[-1]
    return (4*counts.max(-1)<=M)&(2*(counts@[6,3,1])<=3*M)
def inputs(case,b):
    pop=data(case)
    rng=np.random.default_rng([261226,int(case=='webp'),b])
    ids=np.concatenate([rng.permutation(8) for _ in range(2)]) if case=='sql' else rng.integers(len(pop),size=16)
    idx=rng.integers(pop.shape[-1],size=(16,3,768))
    fail=pop[ids[:,None,None],np.arange(3)[None,:,None],idx]
    route=rng.choice(3,size=(16,768),p=[.6,.3,.1])
    return ids,np.ascontiguousarray(fail,dtype='u1'),np.ascontiguousarray(route,dtype='u1')
def check_matched(fn):
    idx,act=indices()
    old=np.load(P.parent/'releases'/'switch_48.npz')['trace']
    for b in range(256):
        f=data('sql')[:,np.arange(3)[:,None],idx[b,:,:768]]
        g=np.empty((5,16,8),'i')
        fn(12288,np.ascontiguousarray(np.tile(f,(2,1,1))),np.tile(act[b,:768],(16,1)),g)
        for m,j in [(0,0),(1,2)]:
            np.testing.assert_array_equal(g[m,:8,1:6],old[b,:,j,:])
    print('Matched 4096 individual SQL trials with the separate two-policy implementation.')
def simulate(fn,case):
    ids=np.empty((256,16),'i')
    out=np.empty((3,256,5,16,8),'i')
    for b in range(256):
        ids[b],fail,route=inputs(case,b)
        for i,budget in enumerate(BUDGETS):fn(budget,fail,route,out[i,b])
    assert (out[-1,:,1,:,2]>=out[-1,:,0,:,2]).all()
    assert np.all(out[...,0]==np.minimum(768,np.asarray(BUDGETS)[:,None,None,None]-out[...,1].cumsum(-1)+out[...,1]))
    assert np.all(out[...,1]<=out[...,0])
    assert np.all((out[...,3:6].sum(-1)+15)//16*16==out[...,1])
    np.savez_compressed(P/(case+'.npz'),ids=ids.astype('i2'),trace=out.astype('i2'),methods=METHODS,budgets=BUDGETS)
    return ids,out
def ci(y):
    avg=y.mean()
    d=t.ppf(.975,len(y)-1)*y.std(ddof=1)/np.sqrt(len(y))
    return avg,avg-d,avg+d
def summarize(case,ids,out):
    rows=[]; contrasts=[]
    el=eligible(case)[ids]
    for budget,trial in zip(BUDGETS,out):
        bill=trial[...,1]
        q=trial[...,2].astype(bool)
        ok=q&el[:,None,:]
        bad=q&~el[:,None,:]
        direct=ok[:,0:1,:]
        failed=(~q)&(bill>0)
        w=trial[...,3:6]@[1,2,4]
        metrics={'qualified':ok,'unsafe':bad,'billed':bill,'failed':failed,'failed_bill':failed*bill,
                 'skipped':bill==0,'missed':el[:,None,:]&~ok,'gained':ok&~direct,'lost':direct&~ok,
                 'actual':trial[...,3:6].sum(-1),'weighted':w,'pretarget':trial[...,7]}
        m={k:v.sum(-1) for k,v in metrics.items()}
        m['unused']=budget-m['billed']
        for val in [500,1500,3000]:m['net_'+str(val)]=val*m['qualified']-m['billed']
        for j,method in enumerate(METHODS):
            row=dict(case=case,budget=budget,method=method,**{k:v[:,j].mean() for k,v in m.items()})
            row['per_approval']=row['billed']/row['qualified'] if row['qualified']>0 else np.nan
            row['unsafe_total']=int(m['unsafe'][:,j].sum())
            rows.append(row)
            for base in range(2):
                if base==j:continue
                for k in ['qualified','billed','weighted','net_500','net_1500','net_3000']:
                    d=m[k][:,j]-m[k][:,base]
                    contrasts.append([case,budget,method,METHODS[base],k,*ci(d),sum(d>0),sum(d<0)])
    df=pd.DataFrame(rows)
    df.to_csv(P/(case+'_summary.csv'),index=False)
    pd.DataFrame(contrasts,columns='case budget method base metric gain low high positive negative'.split()).to_csv(P/(case+'_paired.csv'),index=False)
    print(df.round(3).to_string(index=False))
def main(cases):
    with tempfile.TemporaryDirectory() as d:
        so=Path(d)/'queue.so'
        subprocess.run(['g++','-std=c++17','-shared','-fPIC','-O3',str(P/'queue.cpp'),'-o',str(so)],check=True)
        fn=ct.CDLL(str(so)).queue_study
        u=np.ctypeslib.ndpointer(np.uint8,flags='C_CONTIGUOUS')
        fn.argtypes=[ct.c_int,u,u,np.ctypeslib.ndpointer(np.int32,flags='C_CONTIGUOUS')]
        fn.restype=None
        check_matched(fn)
        for case in cases:summarize(case,*simulate(fn,case))
if __name__=='__main__':main(sys.argv[1:] or ['sql','webp'])
