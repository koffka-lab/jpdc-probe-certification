"""Prospective stopping extension; existing certification protection is unchanged."""
import os
for x in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[x]='1'
import sys,time,json,hashlib
from pathlib import Path
import numpy as np
from scipy.special import betaln
BASE=Path(__file__).resolve().parents[1]
ROOT=BASE if (BASE/'code/scalable_acquisition_v3.py').exists() else BASE/'algorithm_revision/JPDC_Submission_Package/author_reproducibility'
sys.path.insert(0,str(ROOT/'code'))
import scalable_acquisition_v3 as v

def required_counts(n,k,up,lo,a,budget):
 """Lower bound on new cell counts required on the simultaneous CS event.
 Invert the zero-new-failure Jeffreys upper endpoint at a necessary threshold.
 The threshold uses the other action's retained lower bound, not its true risk.
 """
 C=n.shape[0];w=np.array([1-a,a]);theta=(v.EPS-lo[:,[1,0]]*w[::-1])/w
 eta=.04/(3*C);need=up>theta;high=np.full_like(n,int(max(0,budget))+1);low=np.zeros_like(n)
 theta=np.clip(theta,1e-15,1-1e-15)
 for _ in range(int(np.ceil(np.log2(max(2,int(max(0,budget))+2))))):
  mid=(low+high)//2;nn=n+mid
  logM=betaln(k+.5,nn-k+.5)-betaln(.5,.5)-k*np.log(theta)-(nn-k)*np.log1p(-theta)
  passes=(k<=nn*theta+1e-12)&(logM>=-np.log(eta)-1e-9)
  high=np.where(passes,mid,high);low=np.minimum(np.where(passes,low,mid+1),high)
 return np.where(need,low,0)

def features(s,e,L,opt,cpu,step,need):
 a=e['target'];w=np.array(e['weights']);cost=np.array(e['costs']);risk=v.target_bounds(s,a);emp=(s.k+.5)/(s.n+1);r=(1-a)*emp[:,0]+a*emp[:,1]
 ph=(s.j.sum(-1)+.5)/(s.n.sum(-1)+1);g=a*np.sum(w*(cost[:,0]-cost[:,1])*ph);gL=a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2]);gU=a*np.sum(w*(cost[:,0]-cost[:,1])*s.up[:,2]);cap=.2*L
 q=np.quantile(r,[0,.5,.9,1]);ur=np.quantile(risk,[.5,.9,1]);nq=np.quantile(s.n[:,1],[0,.5,1]);slack=max(1,cap-opt)
 qhat=emp[:,1];qt=(v.EPS-(1-a)*s.up[:,0])/a
 nm=s.n[:,1]+1; projected=np.where(qt>qhat,np.maximum(0,nm*((s.up[:,1]-qhat)/np.maximum(qt-qhat,1e-8))**2-nm),1e12)
 forecast=float(np.sum(projected*(1+ph*(cost[:,1]-1))))/L
 return np.array([np.log2(len(w)),np.log10(L),step/300,opt/cap,cpu/v.UNIT/cap,*q,*ur,*(np.log1p(nq)/10),np.mean(risk>v.EPS),g,gL,gU,(L*g-opt)/L,(L*gL-opt)/L,need/slack,np.min(s.lo[:,1]),np.max(s.lo[:,1]),np.mean(emp[:,0]),np.mean(emp[:,1]),np.mean(s.up[:,0]-s.lo[:,0]),np.max(s.up[:,0]-s.lo[:,0]),np.sum(w*w),min(1e6,forecast)],float)

def make_env(seed,C=None):
 rng=np.random.default_rng(seed);C=int(rng.choice([2,8,32,128])) if C is None else C
 # Independent contract-level parameters, with within-contract heterogeneous contexts.
 p0=rng.uniform(.35,.85);p=np.clip(p0+rng.uniform(-.08,.08,C),.2,.95)
 b0=rng.uniform(.015,.055);b=np.clip(b0+rng.uniform(-.005,.005,C),.005,.08)
 q0=rng.uniform(.25,.72);q=np.minimum(p-.001,np.clip(q0+rng.uniform(-.025,.025,C),.1,.8))
 cost0=rng.uniform(3.,10.);cost=np.stack([cost0*rng.uniform(.8,1.2,C),np.full(C,2.)],-1)
 prior=np.full(C,int(rng.choice([1500,3000,6000])))
 weights=rng.lognormal(0,rng.uniform(0,1.2),C);weights/=weights.sum()
 L=float(rng.choice([6000,24000,120000,480000]))
 return dict(id='random',p=p.tolist(),b=b.tolist(),q=q.tolist(),costs=cost.tolist(),prior=prior.tolist(),weights=weights.tolist(),target=.2),L

def trajectory(seed,e,L,maxsteps=300):
 C=len(e['p']);cost=np.array(e['costs']);w=np.array(e['weights']);a=e['target'];rng=np.random.default_rng(seed);n=np.zeros((C,2),int)
 s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int));records=[];states=[];screentime=0;cpu=0
 def acquire(u,count):
  nonlocal cpu
  n1=rng.binomial(count,u);dn=np.stack([count-n1,n1],-1);dj=rng.binomial(dn,np.array(e['p'])[:,None]);dk=rng.binomial(dj,np.stack([e['b'],e['q']],-1)/np.array(e['p'])[:,None]);records.append((dn,dj,dk))
  t=time.perf_counter();v.update(s,dn,dj,dk,cost);cpu+=time.perf_counter()-t
 acquire(np.zeros(C),np.array(e['prior']))
 base=float(s.paid);admitted=s.up[:,0].max()<=v.EPS;reason='baseline_failed';success=False
 gain=a*np.sum(w*(cost[:,0]-cost[:,1])*np.array(e['p']));base_round=np.sum(w*(1+(cost[:,0]-1)*np.array(e['p'])))
 if admitted:
  for step in range(maxsteps+1):
   t=time.perf_counter();opt=float(s.paid)-base;risk=v.target_bounds(s,a);gl=a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2]);gu=a*np.sum(w*(cost[:,0]-cost[:,1])*s.up[:,2]);cpu+=time.perf_counter()-t
   if risk.max()<=v.EPS and L*gl>=opt+cpu/v.UNIT:success=True;reason='certified';break
   if np.any((1-a)*s.lo[:,0]+a*s.lo[:,1]>v.EPS):reason='excluded';break
   if L*gu<opt+cpu/v.UNIT:reason='futility';break
   if step==maxsteps:reason='iteration';break
   active=risk>v.EPS
   if not active.any():active[:]=True
   per=min(50,int(max(0,.2*L-opt)//np.sum(cost.max(-1)*active)))
   if per<1:reason='budget';break
   t=time.perf_counter();req=required_counts(s.n,s.k,s.up[:,:2],s.lo[:,:2],a,.2*L-opt);need=int(req.sum());screentime+=time.perf_counter()-t
   screen=(need>.2*L-opt+1e-8) or (opt+cpu/v.UNIT+need>L*gu+1e-8)
   t=time.perf_counter();x=features(s,e,L,opt,cpu,step,need);ft=time.perf_counter()-t
   states.append(dict(x=x.tolist(),opt=opt,cpu=cpu,screen=bool(screen),screen_cpu=screentime,feature_seconds=ft))
   count=active.astype(int)*per;t=time.perf_counter();u,_=v.choose(s,a,cost,w,count,active);cpu+=time.perf_counter()-t
   acquire(u,count)
 opt=float(s.paid)-base
 return dict(seed=seed,e=e,L=L,C=C,base=base,base_round=base_round,gain=gain,admitted=bool(admitted),success=bool(success),reason=reason,opt=opt,cpu=cpu,states=states,records=[tuple(x.tolist() for x in row) for row in records],screen_cpu=screentime,gain_lower=float(a*np.sum(w*(cost[:,0]-cost[:,1])*s.lo[:,2])))

if __name__=='__main__':
 import argparse,gzip
 p=argparse.ArgumentParser();p.add_argument('--n',type=int,default=20);p.add_argument('--seed',type=int,default=1000);p.add_argument('--out',default='rl_revision/development');args=p.parse_args();out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
 started=time.perf_counter()
 for j in range(args.n):
  seed=args.seed+j;e,L=make_env(seed);d=trajectory(seed,e,L);(out/f'{seed}.json.gz').write_bytes(gzip.compress(json.dumps(d).encode()));print(j,seed,d['C'],L,d['success'],d['reason'],len(d['states']),round(d['opt']),flush=True)

 if __name__=='__main__': (out/f'GENERATION_{args.seed}.json').write_text(json.dumps(dict(seconds=time.perf_counter()-started,n=args.n,seed=args.seed)))
