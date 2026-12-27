"""Simulate policies from the executable census. The controller sees one prefix only."""
from pathlib import Path
import ctypes as ct,subprocess,tempfile,time,csv
import numpy as np
P=Path(__file__).resolve().parent
K=256; N=1536; W=np.array([.6,.3,.1]); names=['no_screen','reserved','joint','sqrt_fixed','cyclic','aggregate','labels','simultaneous','decision_only']
def indices():
    inputs=[];actions=[]
    for b in range(K):
        r=np.random.default_rng(62026000+b)
        inputs.append(r.integers(3395,size=(3,N),dtype=np.int32))
        actions.append(r.choice(3,size=N,p=W))
    return np.stack(inputs),np.array(actions,dtype='u1')

def population():
    with np.load(P/'calibration.npz') as cal,np.load(P/'census.npz') as z:
        return (z['steps']>cal['cutoff'][None,:,None]) | (z['wrong']!=0)
def run(tmp):
    lib=Path(tmp)/'rel.so'
    subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(P/'release.cpp'),'-o',str(lib)],check=True)
    c=ct.CDLL(str(lib));i=ct.c_int
    u=np.ctypeslib.ndpointer(np.uint8,flags='C_CONTIGUOUS')
    d=np.ctypeslib.ndpointer(np.int32,flags='C_CONTIGUOUS')
    c.gate.argtypes=[i,i,i,u,u,d];c.gate.restype=None
    c.locked.argtypes=[i,i,u,d,d];c.locked.restype=None
    idx,actions=indices();pop=population();timing=[]
    # Identical binary streams are evaluated once and remapped to the full panel.
    bits,inverse=np.unique(pop,axis=0,return_inverse=True)
    print('Unique panels',len(bits),flush=True)
    f=np.ascontiguousarray(np.stack([z[np.arange(3)[None,:,None],idx] for z in bits]),dtype=np.uint8)
    a=np.ascontiguousarray(np.tile(actions,(len(bits),1)))
    rows=len(bits)*K
    for cap in [48,24,96]:
        trace=np.empty((len(names),rows,5),np.int32)
        for m in range(len(names)):
            c.gate(m,cap,rows,f,a,trace[m])
        panel=trace.reshape(len(names),len(bits),K,5)[:,inverse].transpose(2,1,0,3)
        assert np.array_equal(panel[:,:,:3,1],np.broadcast_to(panel[:,:,0:1,1],panel[:,:,:3,1].shape))
        assert np.all(panel[:,:,2,0]<=panel[:,:,1,0]) and np.all(panel[:,:,1,0]<=panel[:,:,0,0])
        assert (panel[:,:,:,0]==panel[:,:,:,2:].sum(-1)).all()
        assert panel[:,:,:,0].max()<=cap*16
        tab=np.zeros((len(bits),cap+1,cap+1),np.int32)
        any_pass=np.zeros((len(bits),K),np.int32)
        for j in range(len(bits)):c.locked(cap,K,f[j],tab[j],any_pass[j])
        for m in range(5):assert (panel[:,:,m,1]<=any_pass[inverse].T).all()
        for m in [3,4]:assert (panel[:,:,m,1].sum(0)<=tab[inverse].max(axis=(1,2))).all()
        np.savez_compressed(P/f'trace_{cap}.npz',trace=panel.astype(np.int16),names=names,
                            locked=tab[inverse].astype(np.int16),hindsight=any_pass[inverse].T.astype('u1'))
        print(cap,'mean calls / passes',np.round(panel[:,:,:,:2].mean((0,1)),4),flush=True)
        if cap==48:
            rng=np.random.default_rng(77213);test=np.empty_like(trace[0])
            for t in range(7):
                for m in rng.permutation(len(names)):
                    start=time.perf_counter_ns()
                    c.gate(int(m),cap,rows,f,a,test)
                    rate=(time.perf_counter_ns()-start)/(1000*rows)
                    assert np.array_equal(trace[m],test)
                    timing.append([t,names[m],rows,rate])
    with open(P/'controller.csv','w',newline='') as f:
        wr=csv.writer(f,lineterminator='\n');wr.writerow(['sweep','method','runs','us_per_candidate']);wr.writerows(timing)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:run(t)
