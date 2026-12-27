"""What if repeated requests are billed only on a cache miss?
This re-prices the recorded paths. It does not reschedule them or change the cap.
"""
from pathlib import Path
from argparse import ArgumentParser
import numpy as np
import csv, io
p=Path(__file__).parent
def compute():
    with np.load(p/'transfer.npz') as f:trace=f['trace']
    unique=np.zeros((256,2,3,3),int)
    for b in range(256):
        idx=np.random.default_rng(93172000+b).integers(99,size=(6,1536),dtype=np.int32)
        for i in range(6):
            _,first=np.unique(idx[i],return_index=True)
            hist=np.zeros(1537,int)
            hist[first+1]=1
            unique[b]+=hist.cumsum()[trace[b,:,:,:,3+i]]
        # Recount from sets over the exact executed prefixes, never the bill.
        for j,k,m in np.ndindex(2,3,3):
            used=trace[b,j,k,m]
            assert used[2] == sum(map(int,used[3:]))
            assert used[1] == 16*((int(used[2])+15)//16)
            pairs={(i,int(x)) for i,n in enumerate(used[3:]) for x in idx[i,:n]}
            assert len(pairs) == unique[b,j,k,m]
    assert np.all(unique<=594) and np.all(unique<=trace[:,:,:,:,2])
    assert np.array_equal(unique[:,:,:,1],unique[:,:,:,2])
    s=io.StringIO()
    w=csv.writer(s,lineterminator='\n')
    w.writerow(['from','to','cap','direct_unique','switch_unique','cheaper','dearer','tied'])
    for i in range(2):
        for j,f in enumerate([384,768,1536]):
            v=unique[:,i,j,:]
            dif=v[:,0]-v[:,1]
            w.writerow(['3.13.'+str(i),'3.13.'+str(i+1),f,v[:,0].mean(),v[:,1].mean(),(dif>0).sum(),(dif<0).sum(),(dif==0).sum()])
    return s.getvalue()
if __name__=='__main__':
    ap=ArgumentParser()
    ap.add_argument('--save',action='store_true')
    data=compute();out=p/'cache.csv'
    if ap.parse_args().save:out.write_text(data)
    assert data==out.read_text()
    print(data)
