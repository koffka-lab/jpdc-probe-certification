"""Secondary study in SWITCH.md. Reuses the original 256 paired blocks."""
from evaluate import P,indices,population,N,K
from summarise import ci
import numpy as np
import pandas as pd
import ctypes as ct
from pathlib import Path
import subprocess,tempfile,time

def main(tmp):
    so=Path(tmp)/'switch.so'
    subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(P/'switch.cpp'),'-o',str(so)],check=True)
    fn=ct.CDLL(str(so)).compare_switch
    u=np.ctypeslib.ndpointer(np.uint8,flags='C_CONTIGUOUS')
    fn.argtypes=[ct.c_int]*3+[u,u,np.ctypeslib.ndpointer(np.int32,flags='C_CONTIGUOUS')]
    fn.restype=None
    idx,actions=indices();pop=population()[:8];rows=K*8
    f=np.ascontiguousarray(np.stack([z[np.arange(3)[None,:,None],idx] for z in pop]),dtype='u1')
    a=np.ascontiguousarray(np.tile(actions,(8,1)))
    names=['direct_per_call','switch_none','switch_joint']
    tab=[];dif=[];timing=[];layout=[]
    for cap in [48,24,96]:
        results=np.empty((3,rows,5),np.int32)
        for m in range(3):fn(m,cap,rows,f,a,results[m])
        z=results.reshape(3,8,K,5).transpose(2,1,0,3)
        q=z[:,:,:,1];c=z[:,:,:,0]
        assert np.all(q[:,:,0]<=q[:,:,2]) and np.array_equal(q[:,:,1],q[:,:,2])
        assert np.all(c[:,:,2]<=c[:,:,1])
        hit=q[:,:,0].astype(bool)
        assert np.all(c[:,:,2][hit]<=c[:,:,0][hit])
        assert np.all((c-z[:,:,:,2:].sum(-1)>=0)&(c-z[:,:,:,2:].sum(-1)<16))
        assert np.all(q[:,:4]==0)
        np.savez_compressed(P/f'switch_{cap}.npz',trace=z.astype(np.int16),names=names)
        prev=np.load(P/f'trace_{cap}.npz')['trace'][:,:8]
        assert np.all(q[:,:,0]>=prev[:,:,7,1])
        for j,name in enumerate(names):
            cost=c[:,:,j];good=q[:,:,j]
            tab.append([cap,name,cost.mean(),cost.sum(),np.quantile(cost,.95,method='inverted_cdf'),
                        np.sort(cost.ravel())[-103:].mean(),good.sum(),good.mean(),good[:,:4].sum(),
                        z[:,:,j,2:].sum(-1).mean()])
            for k in range(8):layout.append([cap,name,k,good[:,k].sum(),cost[:,k].mean()])
        for name,x in [('direct_per_call',z[:,:,0]),('switch_none',z[:,:,1]),('direct_batched',prev[:,:,7]),('component_joint',prev[:,:,2])]:
            gain=q[:,:,2]-x[:,:,1];save=x[:,:,0]-c[:,:,2]
            dif.append([cap,name,*ci(gain.mean(1)),*ci(save.mean(1)),int((gain>0).sum()),int((gain<0).sum()),
                        int((save>0).sum()),int((save<0).sum()),int(((gain==0)&(q[:,:,2]==0)&(save<0)).sum())])
        if cap==48:
            test=np.empty_like(results[0]);rng=np.random.default_rng(17834)
            for r in range(7):
                for m in rng.permutation(3):
                    t=time.perf_counter_ns()
                    fn(m,cap,rows,f,a,test)
                    elapsed=(time.perf_counter_ns()-t)/1000/rows
                    assert np.array_equal(test,results[m])
                    timing.append([r,names[m],elapsed])
    for file,rows,cols in [
        ('switch_summary',tab,'cap method mean_charged charged p95 tail approved rate violations mean_actual'),
        ('switch_contrasts',dif,'cap control gain gainlo gainhi saved savelo savehi won lost cheaper dearer dearer_on_dual_failures'),
        ('switch_layouts',layout,'cap method layout approved mean_charged'),
        ('switch_controller',timing,'sweep method us_per_candidate')]:
        df=pd.DataFrame(rows,columns=cols.split())
        df.to_csv(P/(file+'.csv'),index=False,float_format='%.12g')
        if file=='switch_summary':print(df.to_string(index=False))
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:main(t)
