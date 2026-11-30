"""Cost-minimal exact replay, equally certified controls and observed-action contracts."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import argparse,json,time
import numpy as np,pandas as pd
from scipy.optimize import minimize_scalar
from outage_core import *
V=R/'revision';V.mkdir(exist_ok=True);CON=V/'contracts';CON.mkdir(exist_ok=True)
EPS=[.04,.06,.08,.10,.12,.14,.16,.20,.30]
METHODS2=['uniform9','normalized9','cheap9','direct_reactive','direct_r2','direct_r4','direct_long','heuristic8','fedcs_count','cafe','mass9']
LABEL2={'uniform9':'Uniform nine','normalized9':'Normalized envelope','cheap9':'Cost-minimal envelope','direct_reactive':'Direct reactive','direct_r2':'Direct reserve 2','direct_r4':'Direct reserve 4','direct_long':'Direct long','heuristic8':'Direct heuristic family','fedcs_count':'FedCS count adaptation','cafe':'CAFe deadline adaptation','mass9':'Missing-mass planner'}

def cheap_logger(policies,nu=None,cost=COST):
 m=np.max(np.asarray(policies),axis=0);z=m.sum(1);maximum=1/float(z.max());nu=maximum if nu is None else float(nu);assert 0<nu<=maximum+1e-12
 c=np.broadcast_to(cost,m.shape);rho=nu*m;minimum=c.argmin(1);rho[np.arange(len(m)),minimum]+=np.maximum(0,1-rho.sum(1));assert np.allclose(rho.sum(1),1);assert np.all(rho>=nu*m-1e-12)
 return rho,nu

def log_details(n,seed,regime,rho):
 w=worlds(n,subseed(seed,101),regime);a=draw_policy(rho,w['h'],np.random.default_rng(subseed(seed,102)));o=outcome(w,a)
 uploads=np.isfinite(w['initial']).sum((1,2))+(np.isfinite(w['reserve'])&MASK[a]).sum(1)
 return dict(h=w['h'],action=a,failure=o['failure'],counts=o['counts'],deadline=o['deadline'],reserves=o['reserves'],messages=6+o['reserves']+uploads)

def costs(log):return dict(rounds=len(log['h']),time=float(log['deadline'].sum()),invitations=int((6+log['reserves']).sum()),messages=int(log['messages'].sum()),reserves=int(log['reserves'].sum()))

def risk_table(log,loss):
 q=np.ones((27,17))
 for h in range(27):
  for a in range(17):
   ix=(log['h']==h)&(log['action']==a)
   if ix.any():q[h,a]=float(np.mean(loss[ix]))
 q[COVERED,:]=0.;q[:,0]=((HIST==0).mean(1))**2
 return q

def heuristic_family():
 f=fixed_policies();r2=[]
 for h in HIST:
  m=sum(1<<g for g in range(3) if h[g]==0);r2.append(0 if not m else ACTIONS.index((2.,m)))
 base=[f['reactive'],deterministic(r2),deterministic(np.where(COVERED,0,ACTIONS.index((2.,7)))),deterministic(np.where(COVERED,0,ACTIONS.index((4.,7)))),f['long']]
 for rate in [.05,.10,.20]:base.append((1-rate)*f['reactive']+rate*f['short'])
 return base

def candidates(plan):
 p,q,_,_=table(plan);binary=[policy_lp(p,q,b)[0] for b in EPS];mq=risk_table(plan,((plan['counts']==0).mean(1))**2);mass=[policy_lp(p,mq,b)[0] for b in [.005,.01,.02,.03,.04,.06,.08,.1,.15]]
 # FedCS-inspired cardinality objective in the common continuation action space.
 # This uses measured conditional count estimates, not privileged per-client oracle times.
 count=np.zeros((27,17))
 for h in range(27):
  for a in range(17):
   ix=(plan['h']==h)&(plan['action']==a)
   count[h,a]=float(plan['counts'][ix].sum(1).mean()) if ix.any() else 0.
 count[:,0]=HIST.sum(1)
 fed=[]
 for cap in [2.,2.6,4.9]:
  allowed=np.flatnonzero(COST<=cap+1e-12);actions=[int(max(allowed,key=lambda a:(count[h,a],-COST[a],-a))) for h in range(27)];fed.append(deterministic(actions))
 # CAFe equation (12), M=1, N=6; homogeneous exponential rate fitted to
 # uncoupled no-reserve observations, including censored nonresponses.
 obs=[]
 for a in range(3):
  ix=plan['action']==a;obs.append((DEAD[a],float(plan['counts'][ix].sum(1).mean()/6),int(ix.sum())))
 fit=minimize_scalar(lambda lam:sum(n*(r-(1-np.exp(-lam*d)))**2 for d,r,n in obs),bounds=(.001,10),method='bounded');lam=float(fit.x)
 def cafe_cost(T):
  x=lam*T;return .3*6*x*np.exp(-x)/(lam*(-np.expm1(-6*x)))+.3/(-np.expm1(-6*x))+(x/lam)*(.5+1/(-np.expm1(-x)))
 ca=int(min(range(3),key=lambda a:cafe_cost(DEAD[a])));cp=deterministic(ca)
 return p,binary,mass,fed,cp,dict(rate=lam,deadline=float(DEAD[ca]),objective=[cafe_cost(t) for t in [1,2,4]],adaptation='CAFe equation 12, M=1, N=6; discrete deadlines and censored-rate fit; common group-weighted aggregation; no iid-model guarantee under injected outages')

def direct_cert(pol,log,delta):
 n=len(log['h']);k=int(log['failure'].sum());return dict(n=n,k=k,upper=upper(k,n,delta),acceptance=1.)

def build(seed,regime,n=9000):
 path=CON/f'{regime}_{seed}_{n}.json'
 if path.exists():return json.loads(path.read_text())
 idx=REGIMES.index(regime);plan=log_details(n,np.random.SeedSequence([seed,idx,1701]),regime,np.full((27,17),1/17));p,binary,mass,fed,cafe,ca=candidates(plan);f=fixed_policies();families={'uniform9':binary,'normalized9':binary,'cheap9':binary,'mass9':mass,'direct_reactive':[f['reactive']],'direct_r2':[deterministic(ACTIONS.index((2.,7)))],'direct_r4':[deterministic(ACTIONS.index((4.,7)))],'direct_long':[f['long']],'heuristic8':heuristic_family(),'fedcs_count':fed,'cafe':[cafe]};res={};meta={};np.savez_compressed(CON/f'{regime}_{seed}_{n}_plan.npz',**plan)
 for j,method in enumerate(METHODS2):
  pols=families[method];K=len(pols);direct=method.startswith('direct_') or method in ['heuristic8','fedcs_count','cafe'];logs=[];certs=[]
  if direct:
   for k,pol in enumerate(pols):
    nn=n//K+(k<n%K);log=log_details(nn,np.random.SeedSequence([seed,idx,1702,j,k]),regime,pol);certs.append(direct_cert(pol,log,DELTA/K));logs.append(log)
   log={key:np.concatenate([x[key] for x in logs]) for key in logs[0]};log['candidate']=np.concatenate([np.full(len(x['h']),k) for k,x in enumerate(logs)]);rho=None;nu=1.
  else:
   if method=='uniform9':rho=np.full((27,17),1/17);nu=1/17
   elif method=='normalized9':rho,nu=envelope_logger(pols)
   else:rho,nu=cheap_logger(pols)
   log=log_details(n,np.random.SeedSequence([seed,idx,1702,j]),regime,rho);certs=[certify_thinned(pol,log,rho,nu,DELTA/K,np.random.SeedSequence([seed,idx,1703,j,k])) for k,pol in enumerate(pols)]
  nominal_cost=[float(np.sum(p[:,None]*pol*COST)) for pol in pols]
  if direct:
   nominal_cost=[float(np.mean(log['deadline'][log['candidate']==k]+.3*log['reserves'][log['candidate']==k])) for k in range(K)]
  good=[k for k,c in enumerate(certs) if c['upper']<=RISK];selected=min(good,key=lambda k:nominal_cost[k]) if good else int(np.argmin([c['upper'] for c in certs]));admitted=bool(good)
  needsplan=method in ['uniform9','normalized9','cheap9','mass9','fedcs_count','cafe'];acq=costs(log);pc=costs(plan) if needsplan else {k:0 for k in acq};total={k:acq[k]+pc[k] for k in acq}
  res[method]=dict(policy=pols[selected].tolist(),index=selected,admitted=admitted,status='certified' if admitted else 'paused_not_certified',upper=certs[selected]['upper'],certificate=certs[selected],candidate_certificates=certs,candidates=[x.tolist() for x in pols],K=K,acceptance=nu,logger=None if rho is None else rho.tolist(),acquisition=total,calibration=acq,planning=pc,nominal_cost=nominal_cost[selected])
  np.savez_compressed(CON/f'{regime}_{seed}_{n}_{method}_audit.npz',**log)
 result=dict(seed=seed,regime=regime,n=n,methods=res,planning_probability=p.tolist(),cafe=ca);path.write_text(json.dumps(result,indent=2));return result

if __name__=='__main__':
 pa=argparse.ArgumentParser();pa.add_argument('--seeds',type=int,default=30);args=pa.parse_args()
 for regime in REGIMES:
  for seed in range(args.seeds):
   c=build(seed,regime);print(regime,seed,{m:x['admitted'] for m,x in c['methods'].items()},flush=True)
