"""Development of shared cell-confidence acquisition versus protected direct audit.
No fixed candidate family penalty: every mixture policy uses the same cell CS.
"""
from prospective import *
from scipy.special import betaln
from itertools import product
AOUT=R/'audit_design';AOUT.mkdir(exist_ok=True)
CHEAP=deterministic(np.where(COVERED,0,1))
SOURCES=np.array(list(product([0.,.25,.5,.75,1.],repeat=2)))
SETS={'independent':REGIMES*0+[REGIMES[0],REGIMES[0]],'shared':[REGIMES[1],REGIMES[1]],'mixed':REGIMES}
ALGOS=['design','direct_best','direct_plausible','direct65','variance','balanced','frozen65','frozen80','frozen90','reactive']

# Two-sided confidence sequence from the Jeffreys beta-binomial mixture.
def cs(n,k,alpha=.04/6):
 n=np.asarray(n,float);k=np.asarray(k,float);q=np.divide(k,n,out=np.full_like(k,.5),where=n>0);z=betaln(k+.5,n-k+.5)-betaln(.5,.5)-np.log(1/alpha)
 def f(p):return z-k*np.log(np.clip(p,1e-300,1))- (n-k)*np.log(np.clip(1-p,1e-300,1))
 lo=np.zeros_like(q);hi=q.copy()
 for _ in range(48):
  mid=(lo+hi)/2;outside=f(mid)>0;lo=np.where(outside,mid,lo);hi=np.where(outside,hi,mid)
 lower=np.where(k==0,0,lo);lo=q.copy();hi=np.ones_like(q)
 for _ in range(48):
  mid=(lo+hi)/2;outside=f(mid)>0;hi=np.where(outside,mid,hi);lo=np.where(outside,lo,mid)
 return np.where(n==0,0,lower),np.where(n==0,1,hi)

def vertices(risk,target=.15):
 ranges=[]
 for c in range(2):
  q0,q1=risk[c];v=q1-q0
  if abs(v)<1e-12:
   if q0>target:return []
   ranges.append((0.,1.))
  elif v>0:
   hi=min(1.,(target-q0)/v)
   if hi<0:return []
   ranges.append((0.,hi))
  else:
   lo=max(0.,(target-q0)/v)
   if lo>1:return []
   ranges.append((lo,1.))
 return [np.array(x) for x in product(*ranges)]

def synth(risk,gain):
 pts=vertices(risk)
 if not pts:return np.zeros(2),0.
 x=max(pts,key=lambda x:(float(x@gain),float(x.sum())));return np.clip(x,0,1),float(x@gain)/2

class Provider:
 def __init__(self,seed,case):self.seed=seed;self.case=case;self.index=0;self.records=[];self.sim_seconds=0.
 def get(self,source,n=100):
  tick=time.perf_counter();rows=[]
  for c in range(2):
   regime=SETS[self.case][c];w=worlds(n//2,[89601,self.seed,self.index,c],regime);rg=np.random.default_rng([89602,self.seed,self.index,c]);macro=(rg.random(n//2)<source[c]).astype(int);aa=draw_policy(REACT,w['h'],rg);bb=draw_policy(CHEAP,w['h'],rg);a=np.where(macro,bb,aa);o=outcome(w,a)
   rows.append(dict(c=np.full(n//2,c),macro=macro,h=w['h'],action=a,y=o['failure'],cost=o['deadline']))
  log={k:np.concatenate([r[k] for r in rows]) for k in rows[0]};self.index+=1;self.records.append(log);self.sim_seconds+=time.perf_counter()-tick;return log
 def save(self,path):np.savez_compressed(path,**{k:np.concatenate([x[k] for x in self.records]) for k in self.records[0]})

def execute(seed,case,L,method,cap_fraction=.2,prior_rows=0):
 provider=Provider(seed,case);n=np.zeros(6,int);k=n.copy();paid=0.;trace=[];start=time.perf_counter();base_paid=0.;base_n=0;lower_run=np.zeros(6);upper_run=np.ones(6);admitted=False;frozen=None;fn=np.zeros(2,int);fk=fn.copy();cap=min(cap_fraction*L,20000);why='baseline_failed';pol=np.zeros(2)
 def acquire(u):
  nonlocal paid,lower_run,upper_run
  log=provider.get(u);paid+=float(log['cost'].sum())
  for c in range(2):
   ix=log['c']==c;n[4+c]+=ix.sum();k[4+c]+=np.sum(~COVERED[log['h'][ix]])
   for a in range(2):
    ix=(log['c']==c)&(log['macro']==a);n[2*c+a]+=ix.sum();k[2*c+a]+=log['y'][ix].sum()
  low,up=cs(n,k);lower_run=np.maximum(lower_run,low);upper_run=np.minimum(upper_run,up);low=lower_run.copy();up=upper_run.copy()
  if frozen is not None:
   for c in range(2):
    ix=log['c']==c;fn[c]+=ix.sum();fk[c]+=log['y'][ix].sum()
  return low,up
 for _ in range(max(30,prior_rows//100)):
  low,up=acquire([0,0]);base_paid=paid;base_n+=100
  if base_n>=prior_rows and up[[0,2]].max()<=.15:admitted=True;why='reactive';break
 if admitted and method!='reactive':
  # Shared modest pilot, charged to every non-reactive workflow.
  if cap>=200:
   low,up=acquire([1,1]);why='continued'
   if method.startswith('frozen'):
    means=((k[:4]+.5)/(n[:4]+1)).reshape(2,2);target=float(method[-2:])/100*.15;vv=vertices(means,target);frozen=max(vv,key=lambda x:x.sum()) if vv else np.zeros(2)
   for t in range(200):
    riskU=up[:4].reshape(2,2);pL=low[4:];pU=up[4:];ph=(k[4:]+.5)/(n[4:]+1);gain=2*pL;alpha,value=synth(riskU,gain);cost=paid-base_paid;over=max(0.,time.perf_counter()-start-provider.sim_seconds)
    # A valid risk policy is generated continuously; repayment is protected by pL.
    if L*value>=cost+over/.002:pol=alpha
    else:pol=np.zeros(2)
    if frozen is not None:
     _,fu=cs(fn,fk,.01/2);fr=np.sum(np.stack([1-frozen,frozen],axis=1)*riskU,axis=1);fv=float(frozen@gain)/2
     if (np.all(fu<=.15) or np.all(fr<=.15)) and L*fv>=cost+over/.002:pol=frozen.copy();why='frozen_certified';trace.append(dict(n=n.tolist(),k=k.tolist(),lower=low.tolist(),upper=up.tolist(),policy=pol.tolist(),value=fv,paid=paid,frozen=frozen.tolist(),fn=fn.tolist(),fk=fk.tolist(),fu=fu.tolist()));break
    trace.append(dict(n=n.tolist(),k=k.tolist(),lower=low.tolist(),upper=up.tolist(),policy=pol.tolist(),value=value,paid=paid))
    if cost+400>cap:why='cap';break
    if frozen is not None:
     means=((k[:4]+.5)/(n[:4]+1)).reshape(2,2);expected_risk=np.sum(np.stack([1-frozen,frozen],axis=1)*means,axis=1)
     future=np.arange(50,5050,50);nn=fn[None,:]+future[:,None];kk=fk[None,:]+future[:,None]*expected_risk[None,:];_,upper_future=cs(nn,kk,.01/2);ok=np.flatnonzero((upper_future<=.15).all(1));needed=2*future[ok[0]] if len(ok) else np.inf
     sourcecost=float(np.mean(1+(3-2*frozen)*ph));benefit=L*max(0.,float(frozen@gain)/2-value)
     if benefit<needed*sourcecost:why='frozen_value_stop';break
     trace[-1].update(source=frozen.tolist());low,up=acquire(frozen);continue
    means=((k[:4]+.5)/(n[:4]+1)).reshape(2,2);plan,_=synth(means,2*ph)
    drisk=low[:4].reshape(2,2) if method=='direct_plausible' else means
    direct=vertices(drisk,.15)+[u for u in SOURCES if np.max((1-u)*drisk[:,0]+u*drisk[:,1])<=.15]
    if not direct:direct=[np.zeros(2)]
    if method=='direct65':direct=vertices(means,.0975) or [np.zeros(2)];direct=[max(direct,key=lambda x:x@ph)]
    options=np.array(direct) if method.startswith('direct') else SOURCES if method=='design' else np.array([[.5,.5]]) if method=='balanced' else SOURCES
    best=None;bestscore=-np.inf;bestvalue=-np.inf
    for u in options:
     for batches in [1,3,10]:
      inc=batches*np.array([50*(1-u[0]),50*u[0],50*(1-u[1]),50*u[1],50,50]);qh=np.clip((k+.5)/(n+1),low,up);decay=np.sqrt((n+1)/(n+inc+1));forecastU=qh+(up-qh)*decay;forecastL=qh-(qh-low)*decay;_,vnew=synth(forecastU[:4].reshape(2,2),2*forecastL[4:]);expected_cost=float(np.mean(1+(3-2*u)*ph))*100*batches
      if cost+expected_cost>cap:continue
      score=L*(vnew-value)-expected_cost
      if method=='variance':
       w=np.array([1-plan[0],plan[0],1-plan[1],plan[1]])/2;variance=qh[:4]*(1-qh[:4]);score=float(np.sum(w*w*variance*(1/(n[:4]+1)-1/(n[:4]+inc[:4]+1))))/expected_cost
      if score>bestscore:bestscore=score;best=u.copy();bestvalue=L*(vnew-value)-expected_cost
    if bestvalue<=0:why='marginal_stop';break
    trace[-1].update(source=best.tolist(),score=float(bestscore));low,up=acquire(best)
 else:cost=0.
 cpu=max(0.,time.perf_counter()-start-provider.sim_seconds)
 return provider,dict(seed=seed,case=case,L=L,method=method,admitted=admitted,policy=pol.tolist(),acquisition=paid,extra=paid-base_paid,base_paid=base_paid,base_n=base_n,cap=cap,cpu_seconds=cpu,trace=trace,reason=why)

def truth(case):
 pp=[];rr=[];cc=[]
 for reg in SETS[case]:
  z=evaluate(reg);pp.append(z['p'][~COVERED].sum());rr.append([np.sum(x*z['joint']) for x in [REACT,CHEAP]]);cc.append([np.einsum('h,ha,a',z['p'],x,DEAD) for x in [REACT,CHEAP]])
 return np.array(pp),np.array(rr),np.array(cc)

def run(split,start,count,prior_rows=0):
 out=AOUT/split;out.mkdir(exist_ok=True);allrows=[]
 for case in SETS:
  p,r,c=truth(case)
  for seed in range(start,start+count):
   for L in [6000,60000]:
    for method in np.random.default_rng([89603,seed,L]).permutation(ALGOS):
     path=out/f'{case}_{seed}_{L}_{method}.json'
     if path.exists():d=json.loads(path.read_text())
     else:
      provider,d=execute(seed,case,L,method,prior_rows=prior_rows);a=np.array(d['policy']);d.update(risk=float(np.max((1-a)*r[:,0]+a*r[:,1])),wait=float(np.mean((1-a)*c[:,0]+a*c[:,1])));d['total']=d['acquisition']+L*d['wait']*d['admitted'];provider.save(path.with_suffix('.npz'));path.write_text(json.dumps(d))
     allrows.append({k:v for k,v in d.items() if k not in ['trace','policy']});print(case,seed,L,method,d['reason'],np.round(d['policy'],2),round(d['total']/L,4),flush=True)
 pd.DataFrame(allrows).to_csv(out/'summary.csv',index=False)

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--split',default='development');ap.add_argument('--start',type=int,default=5000);ap.add_argument('--count',type=int,default=12);ap.add_argument('--prior-rows',type=int,default=0);a=ap.parse_args();run(a.split,a.start,a.count,a.prior_rows)
