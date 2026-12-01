"""Pooled exponential-martingale pricing of optimistic certificate completion."""
import numpy as np
from bounds_core import upper,required_counts,v
def unique_upper(n,k,eta):
 n,k=np.broadcast_arrays(n,k); shape=n.shape
 radix=int(k.max())+1
 if int(n.max())*radix+int(k.max())>=np.iinfo(np.int64).max:raise OverflowError("Endpoint key exceeds int64")
 keys,inverse=np.unique(n.ravel().astype(np.int64)*radix+k.ravel().astype(np.int64),return_inverse=True)
 return upper(keys//radix,keys%radix,eta)[inverse].reshape(shape)
LAM=np.array([.00390625,.0078125,.015625,.03125,.0625,.125,.25,.5,1.,2.])
def pooled_bound(s,a,cost,budget,simple=False,segments=64):
 C=len(s.n);B=max(0,int(np.floor(budget)));eta=v.ALPHA/(3*C)
 # Ville: future cost >= sum m_ci d_ci(lambda) - log(301*K/delta)/lambda.
 p=np.maximum(0,s.lo[:,2]-1e-8)
 d=1-np.log1p(p[:,None,None]*np.expm1(-LAM[None,None,:]*(cost[:,:,None]-1)))/LAM
 penalty=np.log(301*len(LAM)/(.005/8))/LAM
 old=required_counts(s.n,s.k,s.up[:,:2],s.lo[:,:2],a,budget)
 if simple:
  lb=(old[:,:,None]*d).sum(axis=(0,1))
 else:
  cuts=np.unique(np.r_[0,np.rint(np.expm1(np.linspace(0,np.log1p(B+1),segments+1))).astype(int),B+1]);l=cuts[:-1];h=cuts[1:]-1
  us=[]
  for i in range(2):us.append(np.maximum(s.lo[:,i,None],np.minimum(s.up[:,i,None],unique_upper(s.n[:,i,None]+h,s.k[:,i,None]+np.zeros((C,len(h)),int),eta))))
  # Monotone upper endpoints let each baseline box use its cheapest feasible
  # cheap-action box. Binary search avoids the Cartesian pair enumeration.
  theta=(.15-(1-a)*us[0])/a+1e-8/a
  left=np.zeros_like(theta,int);right=np.full_like(left,len(l))
  for _ in range(int(np.ceil(np.log2(len(l)+1)))):
   mid=(left+right)//2;value=np.take_along_axis(us[1],np.minimum(mid,len(l)-1),axis=1)
   ok=(mid<len(l))&(value<=theta)
   right=np.where(ok,mid,right);left=np.minimum(np.where(ok,left,mid+1),right)
  good=left<len(l);l1=l[np.minimum(left,len(l)-1)]
  val=l[None,:,None]*d[:,0,None,:]+l1[:,:,None]*d[:,1,None,:]
  cell=np.min(np.where(good[:,:,None],val,np.inf),axis=1)
  fallback=(B+1)*d.min(axis=1)
  cell=np.maximum(np.minimum(cell,fallback),(old[:,:,None]*d).sum(axis=1))
  lb=cell.sum(axis=0)
 bound=max(float(old.sum()),float(np.max(lb-penalty)))
 return bound,dict(priced=lb.tolist(),penalty=penalty.tolist())
