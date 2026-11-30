"""CPU TCP execution with deadline cancellation, persistent outage episodes and full cost.
All traffic stays on one host. Injected audit episodes are regenerative; operating
system scheduling is not asserted to be independent. Bounds are therefore nominal
physical calibrations, not a proved production-network service guarantee.
"""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import multiprocessing as mp,socket,select,time,json,argparse
import numpy as np,pandas as pd
from outage_tcp import send,receive
from outage_learning import Learner
from revision_data import get
from revision_core import *
OUT=V/'tcp';OUT.mkdir(exist_ok=True)
STRESS=('severe',.002,32768,5)
RICH=('rich',.002,32768,1)
CASES=[('fast',.002,0,1),('slow',.006,0,1),('payload',.002,32768,1),('persistent',.006,32768,5)]

def worker(seed,q):
 d,parts=get('har',seed);net=Learner(d,seed,False);ss=socket.socket();ss.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);ss.bind(('127.0.0.1',0));ss.listen(1);q.put(ss.getsockname()[1]);s,_=ss.accept();s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
 while True:
  obj,_=receive(s)
  if obj['type']=='close':break
  if obj['type']=='cancel':send(s,dict(type='ack',cpu=0.,round=obj['round'],computed=False));continue
  start=time.perf_counter();tick=time.process_time();net.v=obj['params'];rng=np.random.default_rng(obj['random_seed']);rows=parts[obj['identity']];ix=rng.choice(rows,min(32,len(rows)),replace=False);g=net.grad(d['X'][ix],d['y'][ix]);cpu=time.process_time()-tick;delay=obj['delay'];done=False
  while not done:
   remain=max(0.,delay-(time.perf_counter()-start)) if np.isfinite(delay) else 3600.
   if remain==0:send(s,dict(type='gradient',gradient=g,cpu=cpu,round=obj['round'],padding=obj['padding']));done=True;continue
   ready,_,_=select.select([s],[],[],remain)
   if ready:
    cancel,_=receive(s);assert cancel['type']=='cancel' and cancel['round']==obj['round'];send(s,dict(type='ack',cpu=cpu,round=obj['round'],computed=True));done=True
 s.close();ss.close()

class System:
 def __init__(self,seed,unit,padding):
  start=time.perf_counter();self.seed=seed;self.unit=unit;self.padding=bytes(padding);self.d,self.parts=get('har',seed);self.gs=len(self.parts)//3;ctx=mp.get_context('fork');self.sockets=[];self.processes=[]
  for i in range(9):
   q=ctx.Queue();p=ctx.Process(target=worker,args=(seed,q));p.start();port=q.get(timeout=30);s=socket.create_connection(('127.0.0.1',port));s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);self.sockets.append(s);self.processes.append(p)
  self.initialization=time.perf_counter()-start
 def close(self):
  for s in self.sockets:send(s,dict(type='close'));s.close()
  for p in self.processes:p.join(10);assert not p.is_alive()
 def one(self,net,w,t,policy,rng,phase):
  irng=np.random.default_rng([self.seed,t,phase,7011]);ids=[]
  for g in range(3):ids.extend(irng.choice(np.arange(g*self.gs,(g+1)*self.gs),3,replace=False).tolist())
  start=time.perf_counter();pending={};packets={};down=up=0;cpu=0.;canceled=late=0;roundid=phase*100000+t
  def launch(pos,delay):
   nonlocal down
   obj=dict(type='work',round=roundid,params=net.v,identity=ids[pos],random_seed=[self.seed,t,phase,ids[pos],7012],delay=float(delay)*self.unit,padding=self.padding);down+=send(self.sockets[pos],obj);pending[self.sockets[pos]]=pos
  for g in range(3):
   for j in range(2):launch(g*3+j,w['initial'][t,g,j])
  def collect(until):
   nonlocal up,cpu
   while pending:
    remain=until-time.perf_counter()
    if remain<=0:break
    ready,_,_=select.select(list(pending),[],[],remain)
    if not ready:break
    for s in ready:
     obj,n=receive(s);up+=n;cpu+=obj['cpu'];assert obj['type']=='gradient' and obj['round']==roundid;pos=pending.pop(s);packets[pos]=(time.perf_counter()-start,obj['gradient'])
  collect(start+self.unit);time.sleep(max(0.,start+self.unit-time.perf_counter()));early=np.array([sum(pos//3==g and at<=self.unit for pos,(at,_) in packets.items()) for g in range(3)]);h=int(early@np.array([9,3,1]));tick=time.perf_counter();a=int(draw_policy(policy,np.array([h]),rng)[0]);decision=time.perf_counter()-tick;k=int(NRES[a]);deadline=DEAD[a]*self.unit
  for g in np.flatnonzero(MASK[a]):launch(g*3+2,w['reserve'][t,g]*(1+.25*max(k-1,0)))
  collect(start+deadline);time.sleep(max(0.,start+deadline-time.perf_counter()));service=time.perf_counter()-start;reset=time.perf_counter();waiting=dict(pending)
  for s in waiting:down+=send(s,dict(type='cancel',round=roundid))
  while waiting:
   ready,_,_=select.select(list(waiting),[],[],5.)
   if not ready:raise TimeoutError('Cancellation acknowledgement timed out')
   for s in ready:
    obj,n=receive(s);up+=n;cpu+=obj['cpu'];assert obj['round']==roundid
    if obj['type']=='ack':canceled+=int(obj['computed']);waiting.pop(s)
    else:late+=1
  reset_seconds=time.perf_counter()-reset;counts=np.zeros(3,int);buckets=[[] for _ in range(3)]
  for pos,(at,g) in packets.items():
   if at<=deadline:counts[pos//3]+=1;buckets[pos//3].append(g)
   else:late+=1
  G=np.zeros_like(net.v)
  for g,b in enumerate(buckets):
   if b:G+=np.mean(b,axis=0)/3
  return dict(history=h,action=a,failure=bool(np.any(counts==0)),counts=counts.tolist(),deadline=float(DEAD[a]),reserves=k,invited=6+k,received=int(counts.sum()),service_seconds=service,reset_seconds=reset_seconds,decision_seconds=decision,worker_cpu=cpu,bytes_down=down,bytes_up=up,canceled_computed=canceled,late_uploaded=late,wasted=6+k-int(counts.sum()),total_seconds=time.perf_counter()-start),G

def log_array(records):return dict(h=np.array([r['history'] for r in records]),action=np.array([r['action'] for r in records]),failure=np.array([r['failure'] for r in records]),counts=np.array([r['counts'] for r in records]))
def stats(rows):
 if not rows:return dict(wall=0.,service=0.,reset=0.,decision=0.,worker_cpu=0.,bytes=0,canceled=0,late=0,wasted=0,rounds=0)
 f=pd.DataFrame(rows);return dict(wall=float(f.total_seconds.sum()+f.get('acquisition_overhead',pd.Series([0.])).sum()),service=float(f.service_seconds.sum()),reset=float(f.reset_seconds.sum()),decision=float(f.decision_seconds.sum()),worker_cpu=float(f.worker_cpu.sum()),bytes=int(f.bytes_down.sum()+f.bytes_up.sum()),canceled=int(f.canceled_computed.sum()),late=int(f.late_uploaded.sum()),wasted=int(f.wasted.sum()),rounds=len(f))

def run_case(case,seed):
 name,unit,padding,sticky=case;dest=OUT/f'{name}_{seed}.json'
 if dest.exists():return json.loads(dest.read_text())
 sys=System(seed,unit,padding);auditnet=Learner(sys.d,seed,False);allrows=[];summaries=[];start=time.perf_counter();idx=[x[0] for x in CASES+[STRESS,RICH]].index(name)
 def acquire(policy,n,phase):
  phase_start=time.perf_counter();w=worlds(n,np.random.SeedSequence([seed,idx,phase,7020]),'shared_shocks',shift=.20 if name=='severe' else 0.);rng=np.random.default_rng([seed,idx,phase,7021]);rows=[]
  for t in range(n):
   row,_=sys.one(auditnet,w,t,policy,rng,phase);row.update(phase=phase,round=t);rows.append(row)
  rows[0]['acquisition_overhead']=time.perf_counter()-phase_start-sum(r['total_seconds'] for r in rows)
  return rows
 try:
  planrows=acquire(np.full((27,17),1/17),3000 if name=='rich' else 600,1);tick=time.perf_counter();plan=log_array(planrows);p,q,_,_=table(plan);policies=[policy_lp(p,q,e)[0] for e in EPS]+[fixed_policies()['reactive']];planning=time.perf_counter()-tick;allrows.extend([{**r,'method':'planning'} for r in planrows]);order=np.random.default_rng([seed,idx,7022]).permutation(['normalized','cheap','direct','heuristic']).tolist();contracts={}
  for j,method in enumerate(order):
   tick=time.perf_counter()
   if method in ['normalized','cheap']:
    family=policies;rho,nu=(envelope_logger if method=='normalized' else cheap_logger)(family);design=time.perf_counter()-tick;calrows=acquire(rho,3000 if name=='rich' else 1200,10+j);cal=log_array(calrows);tick=time.perf_counter();cert=[certify_thinned(pol,cal,rho,nu,DELTA/len(family),np.random.SeedSequence([seed,idx,j,k,7023])) for k,pol in enumerate(family)];price=[float(np.sum(p[:,None]*pol*COST)) for pol in family];usedplan=planrows
   else:
    family=[fixed_policies()['reactive']] if method=='direct' else heuristic_family();design=time.perf_counter()-tick;calrows=[];cert=[];price=[];nu=1.;direct_refresh=0.;n=300 if method=='direct' else 800
    for k,pol in enumerate(family):
     rr=acquire(pol,n//len(family),100+j*10+k);calrows.extend(rr);cc=log_array(rr);cert_tick=time.perf_counter();cert.append(direct_cert(pol,cc,DELTA/len(family)));price.append(float(np.mean([r['deadline']+.3*r['reserves'] for r in rr])));direct_refresh+=time.perf_counter()-cert_tick
    tick=time.perf_counter();usedplan=[]
   good=[k for k,c in enumerate(cert) if c['upper']<=RISK];selected=min(good,key=lambda k:price[k]) if good else None;refresh=time.perf_counter()-tick+(direct_refresh if method in ['direct','heuristic'] else 0.);pol=family[selected] if good else None;allrows.extend([{**r,'method':method} for r in calrows]);contracts[method]=dict(admitted=bool(good),upper=cert[selected]['upper'] if good else 1.,candidate_certificates=cert,index=selected,policy=None if pol is None else pol.tolist(),nu=nu,acquisition=stats(usedplan+calrows),planning_seconds=planning if usedplan else 0.,design_seconds=design,refresh_seconds=refresh)
   print('TCP v2 audit',name,seed,method,'admitted',bool(good),'elapsed',round(time.perf_counter()-start,1),flush=True)
  trainorder=np.random.default_rng([seed,idx,7024]).permutation(order).tolist()
  for method in trainorder:
   c=contracts[method];net=Learner(sys.d,seed,False);rows=[];jobstart=time.perf_counter()
   if c['admitted']:
    w=worlds(120,np.random.SeedSequence([seed,idx,7025]),'shared_shocks',sticky=sticky,shift=.20 if name=='severe' else 0.);rng=np.random.default_rng([seed,idx,7026]);pol=np.array(c['policy'])
    for t in range(120):
     row,G=sys.one(net,w,t,pol,rng,1000);net.v-=1.6*G;row.update(round=t,method=method);rows.append(row)
   trainingwall=time.perf_counter()-jobstart;tick=time.perf_counter();met,pred,rec=net.evaluate(sys.d['Xt'],sys.d['yt']);evalwall=time.perf_counter()-tick;ss=stats(rows);np.savez_compressed(OUT/f'model_{name}_{seed}_{method}.npz',params=net.v,predictions=pred,class_recalls=rec);pd.DataFrame(rows).to_csv(OUT/f'rounds_{name}_{seed}_{method}.csv',index=False)
   summaries.append(dict(case=name,seed=seed,method=method,unit=unit,padding=padding,sticky=sticky,admitted=c['admitted'],upper=c['upper'],**met,failure=float(np.mean([r['failure'] for r in rows])) if rows else None,training_job_wall=trainingwall,evaluation_wall=evalwall,initialization=sys.initialization,complete_job_seconds=sys.initialization+c['acquisition']['wall']+c['planning_seconds']+c['design_seconds']+c['refresh_seconds']+trainingwall+evalwall,**{'training_'+k:v for k,v in ss.items()},**{'audit_'+k:v for k,v in c['acquisition'].items()}))
  pd.DataFrame(allrows).to_csv(OUT/f'audits_{name}_{seed}.csv',index=False);result=dict(case=name,seed=seed,unit=unit,padding=padding,sticky=sticky,initialization=sys.initialization,planning_seconds=planning,audit_order=order,training_order=trainorder,contracts=contracts,rows=summaries,physical_scope='single-host TCP, actual HAR gradients; cancellable delayed sends, true no-send outages; no server admission adjustment; audit episodes regenerated; OS independence unverified');dest.write_text(json.dumps(result,indent=2));return result
 finally:sys.close()

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--pilot',action='store_true');p.add_argument('--stress',action='store_true');p.add_argument('--rich',action='store_true');a=p.parse_args()
 if a.pilot:
  s=System(991,.002,32768);net=Learner(s.d,991,False);w=worlds(30,99171,'shared_shocks');rng=np.random.default_rng(99171);rows=[]
  try:
   for t in range(30):row,_=s.one(net,w,t,fixed_policies()['reactive'],rng,1);rows.append(row)
  finally:s.close()
  (OUT/'pilot.json').write_text(json.dumps(rows));print(stats(rows))
 elif a.stress or a.rich:
  for seed in np.random.default_rng(7033 if a.rich else 7032).permutation(5):run_case(RICH if a.rich else STRESS,int(seed))
  results=[json.loads(p.read_text()) for p in OUT.glob('*.json') if p.name!='pilot.json'];pd.DataFrame([r for x in results for r in x['rows']]).to_csv(OUT/'summary.csv',index=False)
 else:
  # Randomized contract order as well as within-contract method order.
  tasks=[(c,s) for c in CASES for s in range(5)];order=np.random.default_rng(7031).permutation(len(tasks));results=[]
  for k in order:
   c,s=tasks[k];results.append(run_case(c,s));pd.DataFrame([r for x in results for r in x['rows']]).to_csv(OUT/'summary.csv',index=False)
