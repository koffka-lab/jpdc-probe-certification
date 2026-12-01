import numpy as np
from scipy.special import betaln
import primitives as v

def required_counts(n,k,up,lo,a,budget):
 """Lower bound on new cell counts required on the simultaneous CS event.
 Invert the zero-new-failure Jeffreys upper endpoint at a necessary threshold.
 The threshold uses the other action's retained lower bound, not its true risk.
 """
 C=n.shape[0];w=np.array([1-a,a]);theta=(v.EPS-lo[:,[1,0]]*w[::-1])/w
 eta=v.ALPHA/(3*C);need=up>theta;high=np.full_like(n,int(max(0,budget))+1);low=np.zeros_like(n)
 theta=np.clip(theta,1e-15,1-1e-15)
 for _ in range(int(np.ceil(np.log2(max(2,int(max(0,budget))+2))))):
  mid=(low+high)//2;nn=n+mid
  logM=betaln(k+.5,nn-k+.5)-betaln(.5,.5)-k*np.log(theta)-(nn-k)*np.log1p(-theta)
  passes=(k<=nn*theta+1e-12)&(logM>=-np.log(eta)-1e-9)
  high=np.where(passes,mid,high);low=np.minimum(np.where(passes,low,mid+1),high)
 return np.where(need,low,0)


def upper(n,k,eta):
 n=np.asarray(n);k=np.asarray(k);q=np.divide(k,n,out=np.zeros_like(n,dtype=float),where=n>0);left=q.copy();right=np.ones_like(q);z=betaln(k+.5,n-k+.5)-betaln(.5,.5)+np.log(eta)
 for _ in range(30):
  mid=(left+right)/2;f=z-k*np.log(np.maximum(mid,1e-300))-(n-k)*np.log1p(-np.minimum(mid,1-1e-15));outside=f>0;right=np.where(outside,mid,right);left=np.where(outside,left,mid)
 return np.where(n==0,1,np.maximum(0,left-1e-10))

