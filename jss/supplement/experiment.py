"""Generate 300 independent CPU portfolio blocks, with turn-key deterministic replay."""
import ctypes as ct, os, subprocess, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
P=Path(__file__).resolve().parent
O=P/'results'; O.mkdir(exist_ok=True)
def build():
    subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(P/'engine.cpp'),'-o',str(P/'engine.so')],check=True)
if __name__=='__main__' or not (P/'engine.so').exists(): build()
lib=ct.CDLL(str(P/'engine.so'))
i,d=ct.c_int,ct.c_double
ai=np.ctypeslib.ndpointer(np.int32,flags='C_CONTIGUOUS')
ad=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
lib.paths.argtypes=[i,i,ad,ai,d,d,ai,ai,ai,ai,i,i,ai,ai,ai];lib.paths.restype=None
lib.endpoint.argtypes=[i,i,d];lib.endpoint.restype=d
lib.bound.argtypes=[i,i,ai,ad,d,i];lib.bound.restype=i
names=['none','guard','budget','joint','order','adapt_joint','direct','direct_order','adapt']
S=16; L=80; caps=[16,40,80]; shares=[.25,.50,.75,1.]
def run(w,c,epsilon,alpha,prior,batches,pooled,charges,index,mode):
    l=len(pooled)
    a=np.empty((3,l*S+1),np.int32)
    lib.paths(len(w),l,w,c,epsilon,alpha,prior,batches,pooled,charges,index,mode,*a)
    return a
def check(T):
    assert np.all(T[:,0]<=np.arange(T.shape[-1]))
    assert np.all(T[:,0]>=0)
    for m in (1,2,3,4,5,7):
        base={5:8,7:6}.get(m,0)
        assert np.array_equal(T[m,2],T[base,2])
        assert np.all(T[m,0]<=T[base,0])
    assert np.all(T[3,0]<=T[2,0]) and np.all(T[4,0]<=T[3,0])
def instance(rng,k):
    w=np.arange(k,0,-1,dtype=float);w/=w.sum()
    c=np.array([1+j%3 for j in range(k)],np.int32)
    g=rng.integers(3)
    base=rng.uniform(*[(.005,.045),(.08,.17),(.21,.35)][g])
    p=np.maximum(.001,base+rng.uniform(-.025,.025,k))
    draws=rng.random((k,L*S))<p[:,None]
    obs=draws.reshape(k,L,S).sum(2,dtype=np.int32)
    warm=rng.binomial(S,p).astype(np.int32)
    actions=rng.choice(k,size=L*S,p=w)
    idx=np.zeros(k,int);y=np.empty(L*S,np.int32)
    for j in range(k):
        mask=actions==j;y[mask]=draws[j,:mask.sum()]
    mix=y.reshape(L,S).sum(1,dtype=np.int32)
    fee=c[actions].reshape(L,S).sum(1,dtype=np.int32)
    return (k,g,p@w,int(c.sum()*S),*list(p)+[-1.]*(5-k)),(w,c,.2,.05,warm,obs,mix,fee,0)
def block(b):
    rng=np.random.default_rng(31415900+b)
    X=np.zeros((2,len(caps),len(shares),len(names),12,4),np.int16)
    meta=[]; num=np.arange(len(names))
    for t,k in enumerate(rng.permutation([2,3,5]*4)):
        par,data=instance(rng,k)
        meta.append(par)
        for warm in [0,1]:
            args=list(data)
            if not warm: args[4]=np.full(k,-1,np.int32)
            T=np.stack([run(*args,m) for m in num])
            check(T)
            for ci,cap in enumerate(caps):
                for qi,share in enumerate(shares):
                    left=int(12*S*cap*share)-X[warm,ci,qi,:,:t,0].sum(axis=-1)
                    limit=np.minimum(left,cap*S)
                    assert limit.min()>=0
                    X[warm,ci,qi,:,t,:3]=T[num,:,limit]
                    X[warm,ci,qi,:,t,3]=limit
    return X,np.asarray(meta)
if __name__=='__main__':
    workers=int(os.getenv('JSS_PROCESSES','5'))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        result=list(pool.map(block,range(300),chunksize=3))
    a,p=map(np.stack,zip(*result))
    np.savez_compressed(O/'blocks.npz',trace=a,parameters=p,names=names,caps=caps,shares=shares)
    print('trace',a.shape, 'parameters',p.shape, 'array order documented in README')
    print('primary',a[:,0,1,1,:,:,2].sum(-1).mean(0))

