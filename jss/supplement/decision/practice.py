"""Exploratory route visibility and capacity accounting, paired on the original queues.

Run with --save to regenerate. Without it, compare against the stored results.
"""
import argparse
import ctypes as ct
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import numpy as np
import pandas as pd
from queues import P, METHODS, BUDGETS, inputs, eligible, ci
from audit import oracle, accounting, risks

def process(case, fn, save, quick):
    with np.load(P/(case+'.npz')) as z:
        ids=z['ids']
        planned=z['trace'].astype(np.int32)
        np.testing.assert_array_equal(z['budgets'],BUDGETS)
        np.testing.assert_array_equal(z['methods'],METHODS)
    good=eligible(case)[ids]
    np.testing.assert_array_equal(good,risks(case)[ids])
    live=np.empty_like(planned)
    extra=np.empty(planned.shape[:-1],dtype=np.int16)
    for b in range(256):
        index,f,a=inputs(case,b)
        np.testing.assert_array_equal(index,ids[b])
        for i,budget in enumerate(BUDGETS):
            fn(budget,f,a,live[i,b])
        # Two different questions: keep each proposal's original cap, then
        # recompute the balance after each proposal. Only the latter is a queue.
        for k in range(16):
            decide=oracle(f[k],a[k],scheduled=False)
            for m in range(5):
                for i in range(3):
                    old=planned[i,b,m,k]
                    fixed=decide(m,int(old[0]))
                    assert fixed[2]==old[2] and fixed[1]>=old[1]
                    if old[2]:assert tuple(old)==fixed
                    extra[i,b,m,k]=fixed[1]-old[1]
                    if not quick or b in (0,127,255):
                        row=live[i,b,m,k]
                        assert tuple(row)==decide(m,int(row[0])),(case,b,k,m,i)
    accounting(live)
    assert np.array_equal(live[-1,...,2],planned[-1,...,2])
    path=P/(case+'_live.npz')
    payload=dict(trace=live.astype('i2'),fixed_extra=extra)
    if save:np.savez_compressed(path,**payload)
    with np.load(path) as z:
        for name,values in payload.items():np.testing.assert_array_equal(z[name],values)
    print(case,'more expensive failures with fixed caps:',int((extra>0).sum()))
    rows=[]; contrasts=[]
    for mode,trial in [('scheduled',planned),('unseen',live)]:
        for i,budget in enumerate(BUDGETS):
            x=trial[i]
            q=x[...,2].astype(bool)
            approvals=q&good[:,None,:]
            correct=approvals.sum(-1)
            bills=x[...,1].sum(-1)
            for m,method in enumerate(METHODS):
                rows.append(dict(application=case,mode=mode,budget=budget,method=method,
                    true_approvals=correct[:,m].mean(),unsafe_total=(q[:,m]&~good).sum(),
                    billed=bills[:,m].mean(),unused=budget-bills[:,m].mean(),
                    gains_total=(approvals[:,m]&~approvals[:,0]).sum(),
                    losses_total=(approvals[:,0]&~approvals[:,m]).sum(),
                    fixed_more_total=(extra[i,:,m]>0).sum() if mode=='unseen' else 0))
            dq=correct[:,1]-correct[:,0]
            dc=bills[:,1]-bills[:,0]
            # One credit prices a billed slot. Value exhausted within the
            # existing queue is already incorporated in its approval count.
            for key,v in [('extra_approvals',dq),('extra_bill',dc),
                          ('metered',1500*dq-dc),('prepaid_expiry',1500*dq),
                          ('prepaid_reusable_half',1500*dq-.5*dc)]:
                contrasts.append([case,mode,budget,key,*ci(v)])
            if case=='sql' and budget==6144 and mode=='scheduled':
                assert (dq.sum(),dc.sum())==(198,316864)
                assert 1500*dq.mean()==1160.15625 and dc.mean()==1237.75
                assert (1500*dq-dc).mean()==-77.59375
    return rows,contrasts

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--save',action='store_true')
    ap.add_argument('--quick',action='store_true')
    args=ap.parse_args()
    if not __debug__ or (args.quick and args.save):raise SystemExit('Use assertions and full audits for regenerating.')
    with TemporaryDirectory() as d:
        so=Path(d)/'queue.so'
        subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(P/'queue.cpp'),'-o',str(so)],check=True)
        fn=ct.CDLL(str(so)).queue_live
        u=np.ctypeslib.ndpointer(np.uint8,flags='C_CONTIGUOUS')
        fn.argtypes=[ct.c_int,u,u,np.ctypeslib.ndpointer(np.int32,flags='C_CONTIGUOUS')]
        fn.restype=None
        rows=[];pairs=[]
        for case in ('sql','webp'):
            x,y=process(case,fn,args.save,args.quick)
            rows.extend(x);pairs.extend(y)
    contrasts=pd.DataFrame(pairs,columns='application mode budget switch_minus_direct mean low high'.split())
    for file,df in [('routing.csv',pd.DataFrame(rows)),('valuation.csv',contrasts)]:
        if args.save:df.to_csv(P/file,index=False)
        pd.testing.assert_frame_equal(df,pd.read_csv(P/file),check_exact=False,rtol=1e-10,atol=1e-10)
    print(contrasts.query("application=='sql' and budget==6144").round(5).to_string(index=False))
    print('PASS. Routing checks and paired valuation calculations.')

if __name__=='__main__':main()
