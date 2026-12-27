"""Predeclared secondary statistical check. See CONFIRM.md."""
import ctypes as ct
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import numpy as np
import pandas as pd
from scipy.stats import beta
from evaluate import population,indices

P=Path(__file__).resolve().parent
N=100000
alloc=np.array([(i,j,48-i-j) for i in range(49) for j in range(49-i)])
assert len(alloc)==1225
alpha=.05/(8*len(alloc)*2)
def call(fn,x):
    counts=np.ascontiguousarray(x,dtype='u1')
    ada=np.empty(len(x),np.int32);both=np.zeros(len(alloc),np.int32);fixed=both.copy()
    fn(len(x),counts,ada,both,fixed)
    return ada,both,fixed

def work(d):
    dest=Path(d)/'confirm.so'
    subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(P/'confirm.cpp'),'-o',str(dest)],check=True)
    fn=ct.CDLL(str(dest)).exhaustive
    fn.argtypes=[ct.c_int,np.ctypeslib.ndpointer('u1',flags='C_CONTIGUOUS')]+[np.ctypeslib.ndpointer('i4',flags='C_CONTIGUOUS')]*3
    fn.restype=None
    pop=population()
    assert all(np.array_equal(pop[:8],pop[j:j+8]) for j in (8,16,24))
    idx,_=indices()
    result=[];archive=[]
    with np.load(P/'trace_48.npz') as ref:
        for layout in range(8):
            z=pop[layout]
            bits=z[np.arange(3)[None,:,None],idx[:,:,:768]].reshape(256,3,48,16)
            a,b,c=call(fn,bits.sum(-1))
            assert np.array_equal(a,ref['trace'][:,layout,2,1])
            assert np.array_equal(c,ref['locked'][layout,alloc[:,0],alloc[:,1]])
            rng=np.random.default_rng(8217000+layout)
            paths=rng.binomial(16,z.mean(1)[None,:,None],size=(N,3,48))
            a,b,c=call(fn,paths);A=int(a.sum())
            x=A-b;y=c-b
            assert np.min(x)>=0 and np.min(y)>=0 and np.all(x+y<=N)
            lower=np.where(x==0,0.,beta.ppf(alpha,x,N-x+1))
            upper=np.where(y==N,1.,beta.ppf(1-alpha,y+1,N-y))
            lb=lower-upper
            i=int(c.argmax());j=int(lb.argmin())
            result.append([layout,N,A,int(c[i]),*alloc[i],(A-c[i])/N,lb[j],*alloc[j]])
            archive.append(np.column_stack([c,b,x,y]))
    columns=['mask','draws','adaptive','best_fixed','fixed_A','fixed_B','fixed_C','advantage','lower95','lower_A','lower_B','lower_C']
    df=pd.DataFrame(result,columns=columns)
    print(df.to_string(index=False),flush=True)
    print('Average over layouts',df[['adaptive','best_fixed','advantage','lower95']].mean())
    df.to_csv(P/'confirmation.csv',index=False,float_format='%.12g')
    np.savez_compressed(P/'confirmation.npz',allocations=alloc,paired=np.array(archive,dtype='i4'))
if __name__=='__main__':
    with TemporaryDirectory() as tmp:work(tmp)
