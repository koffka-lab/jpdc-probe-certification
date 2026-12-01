"""Shared confidence and variance-allocation primitives for the energy application."""
import numpy as np
from scipy.special import betaln
from dataclasses import dataclass
EPS=.15
ALPHA=.04/8
GRID=21
def confidence(n,k,eta,steps=40):
 n=np.asarray(n,float);k=np.asarray(k,float)
 q=np.divide(k,n,out=np.full_like(k,.5),where=n>0)
 z=betaln(k+.5,n-k+.5)-betaln(.5,.5)+np.log(eta)
 left=np.zeros_like(q);right=q.copy()
 for _ in range(steps):
  mid=(left+right)*.5;v=z-k*np.log(np.maximum(mid,1e-300))-(n-k)*np.log(np.maximum(1-mid,1e-300));outside=v>0
  left=np.where(outside,mid,left);right=np.where(outside,right,mid)
 lower=np.where(k==0,0,left);left=q.copy();right=np.ones_like(q)
 for _ in range(steps):
  mid=(left+right)*.5;v=z-k*np.log(np.maximum(mid,1e-300))-(n-k)*np.log(np.maximum(1-mid,1e-300));outside=v>0
  right=np.where(outside,mid,right);left=np.where(outside,left,mid)
 return np.where(n==0,0,lower),np.where(n==0,1,right)


@dataclass
class State:
 n:np.ndarray
 j:np.ndarray
 k:np.ndarray
 lo:np.ndarray
 up:np.ndarray
 paid:np.ndarray
 fn:np.ndarray
 fk:np.ndarray
 def copy(self):return State(*(x.copy() for x in [self.n,self.j,self.k,self.lo,self.up,self.paid,self.fn,self.fk]))


def bounds(s):
 C=s.n.shape[-2]
 nn=np.concatenate([s.n,s.n.sum(-1,keepdims=True)],axis=-1)
 kk=np.concatenate([s.k,s.j.sum(-1,keepdims=True)],axis=-1)
 low,high=confidence(nn,kk,ALPHA/(3*C))
 s.lo=np.maximum(s.lo,low);s.up=np.minimum(s.up,high)


def update(s,dn,dj,dk,costs,direct=False):
 s.n+=dn;s.j+=dj;s.k+=dk
 s.paid+=np.sum(dn+dj*(costs-1),axis=(-2,-1))
 if direct:s.fn+=dn.sum(-1);s.fk+=dk.sum(-1)
 bounds(s)


def target_bounds(s,a,direct=False):
 risk=(1-a)*s.up[...,0]+a*s.up[...,1]
 if direct:risk=np.minimum(risk,confidence(s.fn,s.fk,.01/s.n.shape[-2])[1])
 return risk


def fractional_search(A,B,grid,tol=1e-12,maxiter=64):
 """Exact separable finite product search up to a verified ratio-gap bound.
 A,B,grid: (..., C, m). B must be positive on active context coordinates;
 inactive coordinates have both zero. Per-iteration work/storage O(C*m).
 """
 lam=np.zeros(A.shape[:-2]);ix=np.zeros(A.shape[:-1],int);gap=np.full_like(lam,np.inf)
 dmin=np.sum(np.min(B,axis=-1),axis=-1)
 assert np.all(dmin>0)
 for step in range(maxiter):
  utility=A-lam[...,None,None]*B
  ix=np.argmax(utility,axis=-1)
  aa=np.take_along_axis(A,ix[...,None],-1)[...,0].sum(-1)
  bb=np.take_along_axis(B,ix[...,None],-1)[...,0].sum(-1)
  new=aa/bb
  residual=np.max(A-new[...,None,None]*B,axis=-1).sum(-1)
  gap=np.maximum(0,residual)/dmin
  lam=new
  relative_gap=gap/np.maximum(np.abs(new),np.finfo(float).tiny)
  if np.all(relative_gap<=tol):break
 else:raise RuntimeError('Fractional search did not meet its ratio-gap tolerance')
 u=np.take_along_axis(grid,ix[...,None],-1)[...,0]
 return u,dict(iterations=step+1,gap=float(np.max(gap)),relative_gap=float(np.max(relative_gap)))


def source_arrays(s,a,costs,weights,count,active,kind='variance',restricted=False,m=GRID):
 C=s.n.shape[-2];low=np.zeros(s.n.shape[:-1]);high=np.ones_like(low)
 if restricted:
  delta=s.lo[...,1]-s.lo[...,0]
  bound=np.divide(EPS-s.lo[...,0],delta,out=np.ones_like(delta),where=np.abs(delta)>1e-14)
  high=np.where(delta>1e-14,np.clip(bound,0,1),high)
  low=np.where(delta< -1e-14,np.clip(bound,0,1),low)
 grid=low[...,None]+(high-low)[...,None]*np.linspace(0,1,m)
 q=np.clip((s.k+.5)/(s.n+1),s.lo[...,:2],s.up[...,:2])
 ph=(s.j.sum(-1)+.5)/(s.n.sum(-1)+1)
 inc=np.stack([count[...,None]*(1-grid),count[...,None]*grid],axis=-1)
 if kind=='variance':
  w=np.stack([(1-a)*weights,a*weights],-1)
  A=np.sum(w[...,None,:]**2*q[...,None,:]*(1-q[...,None,:])*(1/(s.n[...,None,:]+1)-1/(s.n[...,None,:]+inc+1)),axis=-1)
 else:
  forecast=q[...,None,:]+(s.up[...,:2]-q)[...,None,:]*np.sqrt((s.n[...,None,:]+1)/(s.n[...,None,:]+inc+1))
  risk=(1-a)*s.up[...,0]+a*s.up[...,1]
  after=(1-a)*forecast[...,0]+a*forecast[...,1]
  A=np.maximum(risk-EPS,0)[...,None]-np.maximum(after-EPS,0)
 B=count[...,None]*(1+ph[...,None]*(costs[...,0,None]-1-(costs[...,0,None]-costs[...,1,None])*grid))
 A=np.where(active[...,None],np.maximum(A,0),0);B=np.where(active[...,None],B,0)
 return A,B,grid


def choose(s,a,costs,weights,count,active,kind='variance',restricted=False):
 A,B,grid=source_arrays(s,a,costs,weights,count,active,kind,restricted)
 return fractional_search(A,B,grid)

