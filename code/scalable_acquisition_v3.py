"""Scalable, statistically protected source acquisition and empirical-transition MDP rollout.
Terminal-gate repair. The frozen v2 controller and observations remain unchanged.
See TERMINAL_CHECK_REVISION.md for the post-confirmation correction.
The MDP model guides decisions; only time-uniform frequentist gates authorize use.
"""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from pathlib import Path
from dataclasses import dataclass
import numpy as np
from scipy.special import betaln
import time,json,argparse,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/scaling';OUT.mkdir(parents=True,exist_ok=True)
EPS=.15;ALPHA=.04;UNIT=.002;GRID=21;BATCH=50;ROLLOUTS=8;DEPTH=32
MAX_ACQUISITION_BATCHES=300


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


class Simulator:
 def __init__(self,seed,e):self.seed=seed;self.e=e;self.step=0;self.seconds=0.;self.records=[]
 def get(self,u,count,baseline=False):
  tick=time.perf_counter();C=len(u);e=self.e
  # Each context has a stable indexed stream; all comparators share these seeds.
  vals=[]
  for c in range(C):
   rng=np.random.default_rng([97501,self.seed,0 if baseline else 1,self.step,c])
   n1=int(rng.binomial(int(count[c]),u[c]));nn=np.array([int(count[c])-n1,n1]);jj=rng.binomial(nn,e['p'][c]);kk=rng.binomial(jj,np.array([e['b'][c],e['q'][c]])/e['p'][c]);vals.append((nn,jj,kk))
  dn,dj,dk=(np.stack([v[i] for v in vals]) for i in range(3))
  self.records.append(dict(step=self.step,baseline=baseline,u=u.tolist(),count=count.tolist(),n=dn.tolist(),j=dj.tolist(),k=dk.tolist()))
  self.step+=1;self.seconds+=time.perf_counter()-tick
  return dn,dj,dk


def mdp_values(s,a,costs,weights,L,base,cap,cpu,choices,seed,depth=DEPTH,rollouts=ROLLOUTS):
 """Monte Carlo one-step policy improvement in a fitted count-state MDP.
 First action is chosen from two scalable policies; continuation uses that same
 policy, reoptimized at every simulated state. Horizon truncation returns
 fallback, making this a finite-rollout approximation, not the optimal MDP.
 The fitted joint-law parameters are fixed within each lookahead and refit
 after actual observations. This is not a Bayesian posterior-optimal solution.
 """
 C=s.n.shape[-2];values=[]
 for kind,restricted in choices:
  # Same predictive seed for both candidate policies: paired Monte Carlo.
  rng=np.random.default_rng([97502,seed]);R=rollouts
  z=State(*(np.broadcast_to(x,(R,)+x.shape).copy() for x in [s.n,s.j,s.k,s.lo,s.up,s.paid,s.fn,s.fk]))
  pp=np.broadcast_to((s.j.sum(-1)+.5)/(s.n.sum(-1)+1),(R,C))
  theta=np.broadcast_to((s.k+.5)/(s.j+1),(R,C,2))
  gain=a*np.sum(weights*(costs[:,0]-costs[:,1])*pp,axis=-1)
  alive=np.ones(R,bool);reward=np.zeros(R);initial=float(s.paid)
  for t in range(depth+1):
   risk=target_bounds(z,a);gL=a*np.sum(weights*(costs[:,0]-costs[:,1])*z.lo[...,2],axis=-1)
   # Planner uses charged measured-so-far overhead; actual return gate charges all work.
   hit=alive & (risk.max(-1)<=EPS) & (L*gL>=z.paid-base+cpu/UNIT)
   reward[hit]=L*gain[hit];alive[hit]=False
   if t==depth or not alive.any():break
   excluded=np.any((1-a)*z.lo[...,0]+a*z.lo[...,1]>EPS,axis=-1)
   gainU=a*np.sum(weights*(costs[:,0]-costs[:,1])*z.up[...,2],axis=-1)
   alive &= ~excluded & (L*gainU>=z.paid-base+cpu/UNIT)
   active=(risk>EPS)&alive[:,None]
   # Once all risks pass but repayment does not, no collection can lower paid cost;
   # additional p evidence may help, so keep all contexts available in that case.
   active=np.where((~active.any(-1)&alive)[:,None],np.ones_like(active),active)
   worst=(active*np.max(costs,axis=-1)).sum(-1)
   per=np.minimum(BATCH,np.floor(np.maximum(0,cap-(z.paid-base))/np.maximum(1,worst))).astype(int)
   alive &= per>0;active &= alive[:,None]
   if not alive.any():break
   count=active*per[:,None]
   # Work only on surviving trajectories to keep zero-cost coordinates out of ratio.
   ids=np.flatnonzero(alive);sub=State(*(x[ids] for x in [z.n,z.j,z.k,z.lo,z.up,z.paid,z.fn,z.fk]))
   u,_=choose(sub,a,costs,weights,count[ids],active[ids],kind,restricted)
   nn1=rng.binomial(count[ids],u);dn=np.stack([count[ids]-nn1,nn1],-1)
   dj=rng.binomial(dn,pp[ids,:,None]);dk=rng.binomial(dj,theta[ids])
   update(sub,dn,dj,dk,costs)
   for dst,src in zip([z.n,z.j,z.k,z.lo,z.up,z.paid,z.fn,z.fk],[sub.n,sub.j,sub.k,sub.lo,sub.up,sub.paid,sub.fn,sub.fk]):dst[ids]=src
  values.append(dict(kind=kind,restricted=restricted,value=float(np.mean(reward-(z.paid-initial))),successes=int((reward>0).sum()),rollouts=R))
 return values


def terminal_gate(s,a,costs,weights,L,optional,cpu,direct=False):
 """Evaluate the ordinary protected gate after the final permitted batch.
 Bounds have already been updated with that batch. The caller charges this
 computation and repeats the repayment check after measuring final overhead.
 """
 risk=target_bounds(s,a,direct)
 gain_lower=float(a*np.sum(weights*(costs[:,0]-costs[:,1])*s.lo[:,2]))
 return dict(riskmax=float(risk.max()),gain_lower=gain_lower,
             success=bool(risk.max()<=EPS and L*gain_lower>=optional+cpu/UNIT))


def run(seed,e,method,L,depth=DEPTH,rollouts=ROLLOUTS,provider=None):
 C=len(e['p']);costs=np.array(e['costs']);weights=np.array(e['weights']);a=e['target'];pr=provider or Simulator(seed,e)
 n=np.zeros((C,2),int);s=State(n.copy(),n.copy(),n.copy(),np.zeros((C,3)),np.ones((C,3)),np.array(0.),np.zeros(C,int),np.zeros(C,int))
 start=time.perf_counter();search=0.;mdptime=0.;cap=.2*L;trace=[]
 update(s,*pr.get(np.zeros(C),np.array(e['prior'],int),baseline=True),costs)
 base=float(s.paid);admitted=bool(np.max(s.up[:,0])<=EPS);success=False;reason='baseline_failed';chosen_kind='variance';mdpcalls=0
 if admitted:
  if method=='reactive':reason='immediate_reactive'
  else:
   for step in range(MAX_ACQUISITION_BATCHES):
    cpu=max(0,time.perf_counter()-start-pr.seconds);opt=float(s.paid)-base
    direct=method=='target';risk=target_bounds(s,a,direct);gL=float(a*np.sum(weights*(costs[:,0]-costs[:,1])*s.lo[:,2]));gU=float(a*np.sum(weights*(costs[:,0]-costs[:,1])*s.up[:,2]))
    row=dict(step=step,optional=opt,cpu=cpu,riskmax=float(risk.max()),gain_lower=gL,n=s.n.tolist(),j=s.j.tolist(),k=s.k.tolist(),lo=s.lo.tolist(),up=s.up.tolist(),fn=s.fn.tolist(),fk=s.fk.tolist());trace.append(row)
    if risk.max()<=EPS and L*gL>=opt+cpu/UNIT:success=True;reason='certified_repaid';break
    if np.any((1-a)*s.lo[:,0]+a*s.lo[:,1]>EPS):reason='target_excluded';break
    if L*gU<opt+cpu/UNIT:reason='economic_futility';break
    active=risk>EPS
    if not active.any():active[:]=True
    per=min(BATCH,int(max(0,cap-opt)//float(np.sum(np.max(costs,axis=-1)*active))))
    if per<1:reason='cap';break
    count=active.astype(int)*per;restricted=method in ['direct_variance','mdp_direct']
    if method.startswith('mdp') and np.min(s.n[active,1])>=200 and step%4==0:
     tick=time.perf_counter();values=mdp_values(s,a,costs,weights,L,base,cap,cpu,[('variance',restricted),('deficit',restricted)],seed*1000+step,depth,rollouts);elapsed=time.perf_counter()-tick;mdptime+=elapsed;mdpcalls+=1;row['mdp_values']=values
     best=max(values,key=lambda v:v['value']);chosen_kind=best['kind']
     # Planning expenditure is paid before deciding to stop. Model values are not guarantees.
     if best['value']<=0:reason='mdp_stop';break
    tick=time.perf_counter()
    if direct:u=np.full(C,a);info=dict(iterations=0,gap=0.)
    else:u,info=choose(s,a,costs,weights,count,active,chosen_kind if method.startswith('mdp') else 'variance',restricted)
    search+=time.perf_counter()-tick;row.update(source=u.tolist(),count=count.tolist(),search_info=info)
    update(s,*pr.get(u,count),costs,direct)
   else:
    cpu=max(0,time.perf_counter()-start-pr.seconds);opt=float(s.paid)-base
    gate=terminal_gate(s,a,costs,weights,L,opt,cpu,method=='target')
    gL=gate['gain_lower'];success=gate['success']
    reason='certified_repaid' if success else 'iteration_cap'
    trace.append(dict(step=MAX_ACQUISITION_BATCHES,optional=opt,cpu=cpu,
                      riskmax=gate['riskmax'],gain_lower=gL,terminal_check=True))
 cpu=max(0,time.perf_counter()-start-pr.seconds);opt=float(s.paid)-base
 if success and L*gL<opt+cpu/UNIT:success=False;reason='final_overhead_gate'
 # Oracle law used only here for evaluation, never supplied to choose/mdp_values.
 truegain=float(a*np.sum(weights*(costs[:,0]-costs[:,1])*np.array(e['p'])))
 base_round=float(np.sum(weights*(1+(costs[:,0]-1)*np.array(e['p']))))
 result=dict(seed=seed,environment=e['id'],C=C,L=L,method=method,admitted=admitted,success=success,reason=reason,baseline=base,optional=opt,controller_seconds=cpu,source_search_seconds=search,mdp_seconds=mdptime,mdp_calls=mdpcalls,true_gain=truegain,true_risk=float(np.max((1-a)*np.array(e['b'])+a*np.array(e['q']))),excess=opt+cpu/UNIT-success*L*truegain,total=base+opt+cpu/UNIT+(L*(base_round-success*truegain) if admitted else 0),base_round=base_round,cap=cap,trace=trace,records=pr.records,env=e,depth=depth,rollouts=rollouts)
 return result


def environment(C,kind):
 x=np.linspace(0,1,C);p=.55+.25*x;b=.025+.01*x;q=.35+.05*x;cost0=4.+2*x;cost1=np.full(C,2.);prior=np.full(C,3000);w=np.full(C,1/C)
 if kind=='heterogeneous':
  b=.03+.025*x;q=.25+.18*x;p=.6+.3*x;cost0=3.+5*x;prior=np.round(1500+3000*(1-x)).astype(int);w=1/np.arange(1,C+1)**1.2;w=w/w.sum()
 elif kind=='infeasible':
  b[-1]=.09;q[-1]=.70;p[-1]=.9
 elif kind!='favorable':raise ValueError(kind)
 return dict(id=kind,p=p.tolist(),b=b.tolist(),q=q.tolist(),costs=np.stack([cost0,cost1],-1).tolist(),prior=prior.tolist(),weights=w.tolist(),target=.2)


def main():
 p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--contexts',type=int,required=True);p.add_argument('--environment',default='favorable');p.add_argument('--horizon',type=int,default=120000);p.add_argument('--method',required=True);p.add_argument('--split',default='development');p.add_argument('--depth',type=int,default=DEPTH);p.add_argument('--rollouts',type=int,default=ROLLOUTS);args=p.parse_args()
 dest=OUT/args.split;dest.mkdir(exist_ok=True);path=dest/f'{args.environment}_C{args.contexts}_L{args.horizon}_{args.seed}_{args.method}.json'
 if path.exists():raise SystemExit('Refusing to overwrite an acquired contract')
 d=run(args.seed,environment(args.contexts,args.environment),args.method,args.horizon,args.depth,args.rollouts);path.write_text(json.dumps(d));print({k:d[k] for k in ['C','L','environment','method','success','reason','optional','controller_seconds','excess']},flush=True)
if __name__=='__main__':main()
