"""Exploratory version and duplicate-profile sensitivity at the primary queue budget."""
from queues import *

def compare(fn):
    # Keep the quality, endpoint inputs and route fixed by queue position.
    # The two newer releases have identical flags on all 64 quality triples.
    pop=data('webp')
    _,first=np.unique(pop,axis=0,return_index=True)
    assert len(first)==96 and np.array_equal(pop[64:128],pop[128:])
    designs=['0.6.1','1.5.0','1.6.0','unique']
    good=eligible('webp')
    idx=np.empty((4,256,16),int)
    val=np.empty((4,256,5,16,8),'i')
    for b in range(256):
        rng=np.random.default_rng([261226,2,b])
        q=rng.integers(64,size=16)
        ii=rng.integers(pop.shape[-1],size=(16,3,768))
        rt=rng.choice(3,p=[.6,.3,.1],size=(16,768)).astype('u1')
        for i,ids in enumerate([q,64+q,128+q,rng.choice(first,size=16)]):
            f=pop[ids[:,None,None],np.arange(3)[None,:,None],ii]
            idx[i,b]=ids
            fn(6144,np.ascontiguousarray(f),rt,val[i,b])
    assert np.array_equal(val[1],val[2])
    rows=[]
    for design,id_,tr in zip(designs,idx,val):
        ok=(tr[...,2]*good[id_][:,None,:]).sum(-1)
        for m,method in enumerate(METHODS):
            rows.append([design,method,ok[:,m].mean(),tr[:,m,:,1].sum(-1).mean(),
                         int(tr[:,m,:,2].sum()-ok[:,m].sum()),*ci(ok[:,m]-ok[:,0])])
    frame=pd.DataFrame(rows,columns='design method correct billed unsafe_total gain lo hi'.split())
    frame.to_csv(P/'robustness.csv',index=False)
    print(frame.round(3).to_string(index=False))
    np.savez_compressed(P/'robustness.npz',ids=idx.astype('i2'),billed=val[...,1].astype('i2'),approval=val[...,2].astype('u1'))
    risks=pop.mean(-1)
    margin=np.c_[risks-.25,risks@np.array([.6,.3,.1])-.15].max(-1)
    a=np.load(P/'webp.npz')
    near=np.abs(margin)<=.025
    rows=[]
    for bi,bud in enumerate(BUDGETS):
        for select,group in [(near&good,'near eligible'),(~near&good,'other eligible'),(near&~good,'near unsafe'),(~near&~good,'other unsafe')]:
            mask=select[a['ids']]
            for m,method in enumerate(METHODS):
                tr=a['trace'][bi,:,m][mask]
                rows.append([bud,group,method,len(tr),sum(tr[:,1]>0),tr[:,2].sum(),tr[:,1].sum()])
    frame=pd.DataFrame(rows,columns='budget group method proposals started approved billed'.split())
    frame.to_csv(P/'boundary.csv',index=False)
    print(frame[frame.budget==6144].to_string(index=False))

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        so=Path(d)/'queue.so'
        subprocess.run(['g++','-std=c++17','-shared','-fPIC','-O3',str(P/'queue.cpp'),'-o',str(so)],check=True)
        fn=ct.CDLL(str(so)).queue_study
        u=np.ctypeslib.ndpointer(np.uint8,flags='C_CONTIGUOUS')
        fn.argtypes=[ct.c_int,u,u,np.ctypeslib.ndpointer(np.int32,flags='C_CONTIGUOUS')]
        fn.restype=None
        compare(fn)
