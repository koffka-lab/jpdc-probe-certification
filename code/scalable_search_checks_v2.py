"""Independent finite-product verification and measured source-search scaling."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import numpy as np,itertools,time,json
from pathlib import Path
from scalable_acquisition_v2 import State,source_arrays,choose,fractional_search,environment,confidence,OUT,ROOT
from scipy.optimize import brentq
from scipy.special import betaln,xlogy,xlog1py

def brute(A,B,grid):
 C,m=A.shape;choices=np.array(list(itertools.product(range(m),repeat=C)))
 rows=np.arange(C)[None,:];scores=A[rows,choices].sum(1)/B[rows,choices].sum(1);i=int(np.argmax(scores))
 return grid[np.arange(C),choices[i]],float(scores[i])

def main():
 rg=np.random.default_rng(12111);checks=[]
 for C,m in [(2,21),(3,11),(4,7),(5,5)]:
  for trial in range(12):
   A=rg.random((C,m));B=.1+rg.random((C,m));grid=np.broadcast_to(np.linspace(0,1,m),(C,m))
   u,info=fractional_search(A,B,grid);v,val=brute(A,B,grid)
   ix=np.rint(u*(m-1)).astype(int);score=A[np.arange(C),ix].sum()/B[np.arange(C),ix].sum();assert abs(score-val)<1e-10
   checks.append(dict(C=C,m=m,error=abs(score-val),iterations=info['iterations']))
 # The optimum must be invariant to a change in score units.
 for C,m in [(2,21),(3,11),(4,7)]:
  for trial in range(12):
   A=rg.random((C,m));B=.1+rg.random((C,m));g=np.broadcast_to(np.linspace(0,1,m),(C,m));v,val=brute(A,B,g)
   for scale in [1e-24,1e-12,1.,1e12,1e24]:
    u,info=fractional_search(A*scale,B,g);ix=np.rint(u*(m-1)).astype(int);score=A[np.arange(C),ix].sum()/B[np.arange(C),ix].sum();assert abs(score-val)/val<1e-10
    checks.append(dict(C=C,m=m,score_scale=scale,error=abs(score-val),iterations=info['iterations']))
 scalar=[]
 for n in [0,1,10,300,3000]:
  for k in sorted(set([0,n//2,n])):
   lo,up=confidence(np.array([n]),np.array([k]),.04/(3*128))
   if n:
    def f(x):return betaln(k+.5,n-k+.5)-betaln(.5,.5)+np.log(.04/(3*128))-xlogy(k,x)-xlog1py(n-k,-x)
    l=0 if k==0 else brentq(f,1e-14,k/n);h=1 if k==n else brentq(f,k/n,1-1e-14)
    assert abs(lo[0]-l)<2e-10 and abs(up[0]-h)<2e-10
   else:assert lo[0]==0 and up[0]==1
   scalar.append((n,k))
 # Equal finite-grid objective checks on actual source scores and plausible intervals.
 for C,m in [(2,21),(3,11),(4,7)]:
  e=environment(C,'heterogeneous');nn=rg.integers(100,3000,(C,2));kk=rg.binomial(nn,np.array([.03,.3]));jj=np.maximum(kk,rg.binomial(nn,.7));ll,uu=confidence(np.concatenate([nn,nn.sum(1,keepdims=True)],1),np.concatenate([kk,jj.sum(1,keepdims=True)],1),.04/(3*C));s=State(nn,jj,kk,ll,uu,np.array(0.),np.zeros(C,int),np.zeros(C,int))
  for kind in ['variance','deficit']:
   for direct in [False,True]:
    A,B,g=source_arrays(s,.2,np.array(e['costs']),np.array(e['weights']),np.full(C,50),np.ones(C,bool),kind,direct,m)
    u,info=fractional_search(A,B,g);v,score=brute(A,B,g)
    indices=np.abs(g-u[:,None]).argmin(1);observed=A[np.arange(C),indices].sum()/B[np.arange(C),indices].sum();assert abs(score-observed)<1e-10
    checks.append(dict(C=C,m=m,kind=kind,direct=direct,error=abs(score-observed),iterations=info['iterations']))
 dest=OUT/'analysis_v2';dest.mkdir(exist_ok=True);report=dict(status='PASS',product_checks=len(checks),max_objective_error=max(x['error'] for x in checks),scalar_confidence_checks=len(scalar),details=checks);(dest/'search_validation.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='details'})
if __name__=='__main__':main()
