"""Prospective budgeted certification. No evaluation oracle is accessible to run().
Development and confirmation use disjoint keys. All acquired prefixes are saved.
"""
from revision_core import *
from scipy.special import logsumexp
import hashlib,sys
P=R/'prospective';P.mkdir(exist_ok=True)
REACT=fixed_policies()['reactive'];UNIFORM=np.full((27,17),1/17)
THETA=np.array([.005,.02,.04,.06,.08,.10,.12,.14])
PHASES=[600,1800,3600,9000];BATCH=100;MAX_AUDIT=3000
METHODS=['reactive','adaptive','direct_seq','family_seq','variance_seq','fixed65','fixed50','no_gate']
HORIZONS=[600,6000,60000,120000]
CONFIG=dict(phases=PHASES,batch=BATCH,max_audit=MAX_AUDIT,baseline_max=3000,
 risk=.15,baseline_alpha=.02,upgrade_alpha=.02,gain_alpha=.01,cap_fraction=.35,
 cap_max=40000,minimum_pilot_reserve=2400,phase_probe=800,baseline_margin_gate=.06,gain_tau_seconds=.002,
 theta=THETA.tolist(),thresholds=[.5,.65,.8],method_order='seeded permutation')

def log_e(n,k):
 return logsumexp(k*np.log(THETA/.15)+(n-k)*np.log((1-THETA)/.85))-np.log(len(THETA))

def kl(q):
 q=np.clip(q,1e-5,.1499)
 return q*np.log(q/.15)+(1-q)*np.log((1-q)/.85)

def retention(pols,rho):
 return np.array([min(1.,float(np.min(rho[pol>1e-12]/pol[pol>1e-12]))) for pol in pols])

class SimProvider:
 def __init__(self,seed,regime,tag):
  self.seed=seed;self.regime=regime;self.tag=tag;self.count={};self.records=[];self.sim_seconds=0.;self.physical=False
 def acquire(self,rho,n,kind,phase):
  tick=time.perf_counter();idx=self.count.get((kind,phase),0);self.count[kind,phase]=idx+1
  # Planning and baseline streams are coupled across methods; audit streams independent.
  tag=0 if kind in [0,1] else self.tag
  key=np.random.SeedSequence([89001,self.seed,REGIMES.index(self.regime),tag,kind,phase,idx])
  log=log_details(n,key,self.regime,rho)
  self.sim_seconds+=time.perf_counter()-tick
  self.records.append(dict(kind=kind,phase=phase,**log));return log
 def save(self,path):
  if not self.records:return
  vals={k:np.concatenate([x[k] for x in self.records]) for k in ['h','action','failure','counts','deadline','reserves','messages']}
  for k in ['kind','phase']:vals[k]=np.concatenate([np.full(len(x['h']),x[k]) for x in self.records])
  np.savez_compressed(path,**vals)

def fit(plan):
 p,q,_,_=table(plan);pols=np.array([policy_lp(p,q,e)[0] for e in EPS]);r=np.einsum('h,kha,ha->k',p,pols,q);c=np.einsum('h,kha,a->k',p,pols,DEAD)
 choices=[]
 for mult in [.5,.65,.8]:
  good=np.flatnonzero(r<=.15*mult+1e-10)
  j=int(min(good,key=lambda k:(c[k],k))) if len(good) else int(np.argmin(r))
  if not any(np.allclose(pols[j],pols[k]) for k in choices):choices.append(j)
 return p,q,pols[choices],r[choices],c[choices],choices

def merge(logs):return {k:np.concatenate([x[k] for x in logs]) for k in logs[0]}

def run(provider,method,H):
 start=time.perf_counter();base_wait=0.;n0=k0=0;trace=[];designs=[];calls=0
 def cpu():return max(0.,time.perf_counter()-start-provider.sim_seconds)
 while n0<CONFIG['baseline_max']:
  l=provider.acquire(REACT,BATCH,0,0);n0+=BATCH;k0+=int(l['failure'].sum());base_wait+=float(l['deadline'].sum())
  if log_e(n0,k0)>=np.log(1/.02):break
 admitted=bool(log_e(n0,k0)>=np.log(1/.02));base_cpu=cpu();budget=(CONFIG['cap_max'] if method in ['fixed65','fixed50'] else min(CONFIG['cap_fraction']*H,CONFIG['cap_max']));paid=0.;planning=0.;audit=0.;selected=REACT.copy();chosen=None;why='baseline_failed' if not admitted else 'reactive_only';planlogs=[];pn=0
 if method!='reactive' and admitted:
  # Prior to the first paid planning record: worst-case pilot plus one audit batch.
  if method not in ['fixed65','fixed50','no_gate'] and k0/n0>CONFIG['baseline_margin_gate']:why='baseline_margin_gate'
  elif budget<CONFIG['minimum_pilot_reserve']+4*BATCH and method!='no_gate':why='preplanning_budget_gate'
  else:
   stages=[9000] if method in ['fixed65','fixed50'] else PHASES
   if method in ['fixed65','fixed50'] and 3*H<4*9000:stages=[];why='fixed_planning_value_gate'
   for e,target in enumerate(stages):
    if paid+4*(target-pn)+4*BATCH>budget:why='planning_launch_guard';break
    while pn<target:
     nn=min(BATCH,target-pn);l=provider.acquire(UNIFORM,nn,1,pn//BATCH);planlogs.append(l);pn+=nn;cc=float(l['deadline'].sum());paid+=cc;planning+=cc
    p,q,pols,pr,pc,indices=fit(merge(planlogs))
    if method in ['fixed65','fixed50']:
     # The second selector may coincide with the first: recompute its original index.
     allpol=np.array([policy_lp(p,q,x)[0] for x in EPS]);rr=np.einsum('h,kha,ha->k',p,allpol,q);cc=np.einsum('h,kha,a->k',p,allpol,DEAD);gg=np.flatnonzero(rr<=(.0975 if method=='fixed65' else .075)+1e-10);j=min(gg,key=lambda k:(cc[k],k)) if len(gg) else int(rr.argmin());pols=allpol[[j]];pr=rr[[j]];pc=cc[[j]];indices=[int(j)]
    K=len(pols);risk_alpha=.02/(len(stages)*K);gain_alpha=.01/(len(stages)*K*MAX_AUDIT//BATCH)
    gainh=np.einsum('ha,a->h',REACT,DEAD)[None,:]-np.einsum('kha,a->kh',pols,DEAD)
    pg=gainh@p;d=dict(phase=e,nplan=pn,indices=indices,policies=pols.tolist(),planning_risk=pr.tolist(),planning_wait=pc.tolist(),risk_alpha=risk_alpha,gain_alpha=gain_alpha);designs.append(d)
    if method!='no_gate' and H*max(pg)<paid+4*BATCH:why='planning_value_gate';break
    rho,nu=cheap_logger(pols,cost=DEAD);sources=np.concatenate([pols,rho[None]],axis=0);ret=np.array([retention(pols,r) for r in sources]);sourcecost=np.einsum('h,sha,a->s',p,sources,DEAD)
    pl=merge(planlogs);cell=pl['h']*17+pl['action'];nuis_n=np.bincount(cell,minlength=459).reshape(27,17);nuis_k=np.bincount(cell,weights=pl['failure'],minlength=459).reshape(27,17);
    n=np.zeros(K,int);k=np.zeros(K,int);hn=np.zeros(27,int);passed=np.zeros(K,bool);srcn=np.zeros(K+1);D=np.ones((27,17));W=pols**2*(q*(1-q))[None];pred=np.einsum('kha,ha->kh',pols,q);V=np.sum(p[None]*(pred-(pred@p)[:,None])**2,axis=1)
    for b in range(MAX_AUDIT//BATCH):
     if paid+4*BATCH>budget:why='audit_launch_guard';break
     # Predictable policy/source decisions see only previous observations.
     qr=(k+10*pr)/(n+10);info=kl(qr);remaining=np.maximum(1.,np.log(1/risk_alpha)-np.array([log_e(int(nn),int(kk)) for nn,kk in zip(n,k)]));need=remaining/info
     merits=np.maximum(0.,H*pg-paid-need*pc);merits=np.where(qr<.15,merits,0.)
     weights=merits/max(1e-12,float(merits.sum())) if merits.sum()>0 else np.ones(K)/K
     if method in ['direct_seq','fixed65','fixed50']:s=int(np.argmax(weights*info/pc))
     elif method=='family_seq':s=K
     elif method=='variance_seq':
      # Biswas-Zhu criterion, finite tabular plug-in, common safe stopping wrapper.
      # Fixed planning nuisance estimates; batched rather than their one-row refit.
      qv=(nuis_k+.5)/(nuis_n+1);qv[COVERED,:]=0;qv[:,0]=~COVERED;pv=(p*pn+hn)/(pn+hn.sum());W=pols**2*(qv*(1-qv))[None];pred=np.einsum('kha,ha->kh',pols,qv);V=np.sum(pv[None]*(pred-(pred@pv)[:,None])**2,axis=1)
      G=np.einsum('h,kha,ha->k',pv,W,1/D)+V/(1+srcn.sum()*BATCH)
      temp=.5/max(1.,float(srcn@sourcecost)*BATCH)**.4
      om=np.exp(max(1.,float(srcn@sourcecost)*BATCH)*(G-G.max())/max(temp,1e-12));om/=om.sum()
      scores=[]
      for ss in range(K+1):
       inc=BATCH*sources[ss];delta=np.einsum('h,kha,ha->k',pv,W,inc/(D*(D+inc)))+V*(1/(1+srcn.sum()*BATCH)-1/(1+(srcn.sum()+1)*BATCH))
       scores.append(float(om@delta/sourcecost[ss]))
      support=pols.max(0)>1e-12;ku=float(sources.mean(0)[support].min());cov=float((np.einsum('s,sha->ha',srcn,sources)/max(1.,srcn.sum()))[support].min());forced=cov<(ku/8)*max(1.,BATCH*srcn.sum())**(-.1)
      s=int(np.argmin(srcn)) if np.any(srcn==0) or forced else int(np.argmax(scores))
     else:s=int(np.argmax((ret@(weights*info))/sourcecost))
     l=provider.acquire(sources[s],BATCH,2,e);cc=float(l['deadline'].sum());paid+=cc;audit+=cc;srcn[s]+=1;D+=BATCH*sources[s];hn+=np.bincount(l['h'],minlength=27)
     cell=l['h']*17+l['action'];nuis_n+=np.bincount(cell,minlength=459).reshape(27,17);nuis_k+=np.bincount(cell,weights=l['failure'],minlength=459).reshape(27,17)
     rng=np.random.default_rng([89002,provider.seed,provider.tag,H,e,b]);accepted=[]
     for j in range(K):
      prob=ret[s,j]*pols[j,l['h'],l['action']]/sources[s,l['h'],l['action']];mask=rng.random(BATCH)<np.clip(prob,0,1);n[j]+=int(mask.sum());k[j]+=int(l['failure'][mask].sum());accepted.append(np.flatnonzero(mask).tolist())
      passed[j]|=log_e(int(n[j]),int(k[j]))>=np.log(1/risk_alpha)
     mean=gainh@hn/hn.sum();rad=np.ptp(gainh,axis=1)*np.sqrt(np.log(1/gain_alpha)/(2*hn.sum()));lo=mean-rad;hi=mean+rad;extra_cpu=max(0.,cpu()-base_cpu);charged=paid+extra_cpu/CONFIG['gain_tau_seconds']
     good=np.flatnonzero(passed&(H*lo>=charged))
     trace.append(dict(phase=e,batch=b,source=s,n=n.tolist(),k=k.tolist(),log_e=[float(log_e(int(nn),int(kk))) for nn,kk in zip(n,k)],passed=passed.tolist(),gain_lower=lo.tolist(),gain_upper=hi.tolist(),paid=paid,charged=charged,accepted=accepted))
     if len(good):
      j=int(max(good,key=lambda j:lo[j]));selected=pols[j];chosen=dict(phase=e,index=j,lower_gain=float(lo[j]),charged=charged);why='repaid_upgrade';break
     if method!='no_gate' and H*max(hi)<charged+4*BATCH:why='audit_value_gate';break
     # Stop spending on the current family when planning can be refined and observed risks are poor.
     if method not in ['fixed65','fixed50','no_gate'] and (b+1)*BATCH>=CONFIG['phase_probe'] and n.min()>=200 and not passed.any() and np.all((k+1)/(n+2)>.17):why='expand_planning';break
    if chosen is not None or why in ['audit_value_gate','audit_launch_guard']:break
    if e+1<len(stages):
     additional=4*(stages[e+1]-pn)+4*BATCH
     if method!='no_gate' and H*max(pg)<paid+additional:why='expansion_value_gate';break
 cpu_total=cpu();return dict(method=method,H=H,admitted=admitted,upgraded=chosen is not None,reason=why,baseline_n=n0,baseline_k=k0,baseline_wait=base_wait,baseline_cpu=base_cpu,planning_n=pn,planning_wait=planning,audit_wait=audit,extra_wait=paid,budget=budget,cpu_seconds=cpu_total,extra_cpu=max(0.,cpu_total-base_cpu),acquisition=base_wait+paid,policy=selected.tolist() if admitted else None,chosen=chosen,designs=designs,trace=trace)

def evaluate(regime):
 path=P/f'evaluation_{regime}.npz'
 if not path.exists():
  n=500000;w=worlds(n,[89003,REGIMES.index(regime)],regime);p=np.bincount(w['h'],minlength=27)/n;joint=np.array([np.bincount(w['h'],weights=outcome(w,a)['failure'],minlength=27)/n for a in range(17)]).T;np.savez_compressed(path,p=p,joint=joint,n=n)
 return dict(np.load(path))

def contract(seed,regime,split,methods=METHODS,horizons=HORIZONS):
 out=P/split;out.mkdir(exist_ok=True);truth=evaluate(regime)
 for H in horizons:
  for mi in np.random.default_rng([89004,seed,H,REGIMES.index(regime)]).permutation(len(methods)):
   m=methods[mi];path=out/f'{regime}_{seed}_{H}_{m}.json'
   if path.exists():continue
   provider=SimProvider(seed,regime,METHODS.index(m)+1);result=run(provider,m,H);result.update(seed=seed,regime=regime,split=split)
   if result['admitted']:
    pol=np.array(result['policy']);result['risk']=float(np.sum(pol*truth['joint']));result['wait']=float(np.einsum('h,ha,a',truth['p'],pol,DEAD));result['total_wait']=result['acquisition']+H*result['wait'];result['total_seconds']=.002*result['total_wait']+result['cpu_seconds']
   provider.save(path.with_suffix('.npz'));path.write_text(json.dumps(result));print(split,regime,seed,H,m,result['reason'],result['planning_n'],round(result.get('wait',0),3),round(result['extra_wait']),flush=True)

def collect(split):
 rows=[]
 for path in (P/split).glob('*.json'):
  d=json.loads(path.read_text());rows.append({k:v for k,v in d.items() if k not in ['policy','chosen','designs','trace']});rows[-1]['family_batches']=sum(t['source']==len(d['designs'][t['phase']]['policies']) for t in d['trace']);rows[-1]['direct_batches']=len(d['trace'])-rows[-1]['family_batches']
 pd.DataFrame(rows).to_csv(P/split/'summary.csv',index=False)

if __name__=='__main__':
 pa=argparse.ArgumentParser();pa.add_argument('--split',default='development');pa.add_argument('--start',type=int,default=2000);pa.add_argument('--count',type=int,default=4);pa.add_argument('--horizons',type=int,nargs='+',default=HORIZONS);pa.add_argument('--methods',nargs='+',default=METHODS);args=pa.parse_args()
 for regime in REGIMES:
  for seed in range(args.start,args.start+args.count):contract(seed,regime,args.split,args.methods,args.horizons)
 collect(args.split)
