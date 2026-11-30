"""Matched replacement-policy acquisition: shared CS for every acquisition method."""
from audit_design import *
TARGET_METHODS=['probe','direct_plausible','direct_empirical','direct_target','balanced']

def task(seed,case,target=.1,prior=6000,L=60000,method='probe'):
 pr=Provider(seed,case);n=np.zeros(6,int);k=n.copy();lo=np.zeros(6);up=np.ones(6);paid=0.;fn=np.zeros(2,int);fk=fn.copy();phase_active=False;records=[];start=time.perf_counter()
 def acquire(u):
  nonlocal n,k,lo,up,paid
  z=pr.get(u);paid+=float(z['cost'].sum())
  for c in range(2):
   ix=z['c']==c;n[4+c]+=ix.sum();k[4+c]+=(~COVERED[z['h'][ix]]).sum()
   for a in range(2):
    ix=(z['c']==c)&(z['macro']==a);n[c*2+a]+=ix.sum();k[c*2+a]+=z['y'][ix].sum()
  if phase_active and method=='direct_target':
   for c in range(2):
    ix=z['c']==c;fn[c]+=ix.sum();fk[c]+=z['y'][ix].sum()
  ll,uu=cs(n,k);lo=np.maximum(lo,ll);up=np.minimum(up,uu)
 for _ in range(prior//100):acquire([0,0])
 phase_active=True;base=paid;admitted=bool(up[[0,2]].max()<=.15);success=False;why='baseline_failed';budget=min(.2*L,20000)
 if admitted:
  why='budget'
  for t in range(200):
   risk=((1-target)*up[[0,2]]+target*up[[1,3]]);lower_gain=float(2*target*np.mean(lo[4:]));upper_gain=float(2*target*np.mean(up[4:]));extra=paid-base;cpu=max(0.,time.perf_counter()-start-pr.sim_seconds)
   _,fu=cs(fn,fk,.01/2);risk_test=np.minimum(risk,fu) if method=='direct_target' else risk
   records.append(dict(fn=fn.tolist(),fk=fk.tolist(),fu=fu.tolist(),n=n.tolist(),k=k.tolist(),lo=lo.tolist(),up=up.tolist(),risk=risk.tolist(),paid=paid,lower_gain=lower_gain))
   if risk_test.max()<=.15 and L*lower_gain>=extra+cpu/.002:success=True;why='certified_repaid';break
   if extra+400>budget or L*upper_gain<extra+100:why='cost_stop';break
   qh=np.clip((k+.5)/(n+1),lo,up);ph=qh[4:];means=qh[:4].reshape(2,2)
   if method=='direct_target':options=np.array([[target,target]])
   elif method=='balanced':options=np.array([[.5,.5]])
   elif method.startswith('direct'):
    rr=lo[:4].reshape(2,2) if method=='direct_plausible' else means;options=vertices(rr,.15)+[u for u in SOURCES if np.max((1-u)*rr[:,0]+u*rr[:,1])<=.15]
    if not options:options=[np.zeros(2)]
   else:options=SOURCES
   loss=float(np.maximum(risk-.15,0).sum());best=None;score=-np.inf
   for u in options:
    inc=np.array([50*(1-u[0]),50*u[0],50*(1-u[1]),50*u[1],50,50]);pu=qh+(up-qh)*np.sqrt((n+1)/(n+inc+1));risknew=(1-target)*pu[[0,2]]+target*pu[[1,3]];cost=100*float(np.mean(1+(3-2*u)*ph));s=(loss-np.maximum(risknew-.15,0).sum())/cost if loss>0 else 1/cost
    if s>score:score=float(s);best=np.array(u)
   records[-1]['source']=best.tolist();acquire(best)
 cpu=max(0.,time.perf_counter()-start-pr.sim_seconds);p,r,c=truth(case);a=np.array([target,target]) if success else np.zeros(2);wait=float(np.mean((1-a)*c[:,0]+a*c[:,1]));riskactual=float(np.max((1-a)*r[:,0]+a*r[:,1]))
 return pr,dict(seed=seed,case=case,target=target,prior=prior,L=L,method=method,admitted=admitted,success=success,reason=why,base_paid=base,extra=paid-base,acquisition=paid,cpu_seconds=cpu,wait=wait,risk=riskactual,total=paid+L*wait*admitted,records=records)

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--split',default='target_development');ap.add_argument('--start',type=int,default=5000);ap.add_argument('--count',type=int,default=24);ap.add_argument('--cases',nargs='+',default=list(SETS));ap.add_argument('--targets',nargs='+',type=float,default=[.05,.1,.15]);ap.add_argument('--horizon',type=int,default=60000);args=ap.parse_args();out=AOUT/args.split;out.mkdir(exist_ok=True);rows=[]
 for case in args.cases:
  for seed in range(args.start,args.start+args.count):
   for target in args.targets:
    for method in TARGET_METHODS:
     path=out/f'{case}_{seed}_{target}_{method}.json'
     if path.exists():d=json.loads(path.read_text())
     else:
      provider,d=task(seed,case,target=target,method=method,L=args.horizon);provider.save(path.with_suffix('.npz'));path.write_text(json.dumps(d))
     rows.append({k:v for k,v in d.items() if k!='records'});print(case,seed,target,method,d['success'],round(d['extra']),flush=True)
 pd.DataFrame(rows).to_csv(out/'summary.csv',index=False)
