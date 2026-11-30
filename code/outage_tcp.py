"""One-host persistent TCP execution with observed deadlines, real HAR gradients and randomized audits."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import multiprocessing as mp,socket,struct,pickle,select,time,json,argparse
import numpy as np,pandas as pd
from outage_core import *
from outage_learning import Learner,data,clip
OUT=R/'tcp';OUT.mkdir(exist_ok=True)

def send(s,obj):
 b=pickle.dumps(obj,protocol=5);s.sendall(struct.pack('!I',len(b))+b);return len(b)+4

def receive(s):
 def exact(n):
  b=bytearray()
  while len(b)<n:
   x=s.recv(n-len(b))
   if not x:raise ConnectionError('Closed worker connection')
   b.extend(x)
  return bytes(b)
 n=struct.unpack('!I',exact(4))[0];return pickle.loads(exact(n)),n+4

def worker(seed,ready):
 d,parts=data('har',seed);net=Learner(d,seed,False);sock=socket.socket();sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);sock.bind(('127.0.0.1',0));sock.listen(1);ready.put(sock.getsockname()[1]);s,_=sock.accept();s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
 while True:
  obj,_=receive(s)
  if obj is None:break
  begin=time.perf_counter();cpu=time.process_time();net.v=obj['params'];ident=obj['identity'];rng=np.random.default_rng(obj['random_seed']);ix=rng.choice(parts[ident],min(32,len(parts[ident])),replace=False);g=net.grad(d['X'][ix],d['y'][ix]);used=time.process_time()-cpu
  delay=obj['delay'];remain=begin+delay-time.perf_counter()
  if remain>0:time.sleep(remain)
  send(s,dict(gradient=g,cpu=used,identity=ident))
 s.close();sock.close()

class System:
 def __init__(self,seed,unit=.004):
  self.seed=seed;self.unit=unit;self.ctx=mp.get_context('fork');self.sockets=[];self.processes=[];self.d,self.parts=data('har',seed);self.gs=len(self.parts)//3;start=time.perf_counter()
  for _ in range(9):
   q=self.ctx.Queue();p=self.ctx.Process(target=worker,args=(seed,q));p.start();port=q.get(timeout=30);s=socket.create_connection(('127.0.0.1',port));s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);self.sockets.append(s);self.processes.append(p)
  self.init=time.perf_counter()-start
 def close(self):
  for s in self.sockets:send(s,None);s.close()
  for p in self.processes:p.join(timeout=10);assert not p.is_alive()
 def one(self,net,w,t,decision,phase):
  rng=np.random.default_rng(np.random.SeedSequence([self.seed,t,phase,630]));ids=[];epoch=self.gs//2;qrng=np.random.default_rng(np.random.SeedSequence([self.seed,t//epoch,phase,629]))
  for g in range(3):
   pool=np.arange(g*self.gs,(g+1)*self.gs);queue=qrng.permutation(pool);initial=queue[2*(t%epoch):2*(t%epoch)+2];backup=rng.choice(np.setdiff1d(pool,initial));ids.extend([int(initial[0]),int(initial[1]),int(backup)])
  started=time.perf_counter();deadline1=started+self.unit;pending={};packets={};down=up=0
  def launch(pos,delay):
   nonlocal down
   delay=5*self.unit if not np.isfinite(delay) else min(float(delay),5.)*self.unit
   obj=dict(params=net.v,identity=int(ids[pos]),random_seed=[self.seed,t,phase,ids[pos],631],delay=float(delay));down+=send(self.sockets[pos],obj);pending[self.sockets[pos]]=pos
  for g in range(3):
   for j in range(2):launch(3*g+j,w['initial'][t,g,j])
  def collect(until):
   nonlocal up
   while pending:
    remaining=until-time.perf_counter()
    if remaining<=0:break
    ready,_,_=select.select(list(pending),[],[],remaining)
    if not ready:break
    for s in ready:
     obj,n=receive(s);up+=n;packets[pending.pop(s)]=(time.perf_counter()-started,obj)
  collect(deadline1)
  early=np.array([sum(1 for pos,(at,obj) in packets.items() if pos//3==g and at<=self.unit) for g in range(3)]);h=int(early@np.array([9,3,1]));choose_start=time.perf_counter();a=int(decision(h));decision_time=time.perf_counter()-choose_start;k=int(NRES[a]);mask=MASK[a];deadline=DEAD[a]*self.unit
  for g in np.flatnonzero(mask):launch(3*g+2,np.inf if not np.isfinite(w['reserve'][t,g]) else w['reserve'][t,g]*(1+.25*max(k-1,0)))
  collect(started+deadline);close_time=time.perf_counter()-started
  # Drain all launched responses to avoid hidden cross-round backlog.
  drain_start=time.perf_counter()
  while pending:
   ready,_,_=select.select(list(pending),[],[],10)
   if not ready:raise TimeoutError('TCP drain timed out')
   for s in ready:
    obj,n=receive(s);up+=n;packets[pending.pop(s)]=(time.perf_counter()-started,obj)
  drain=time.perf_counter()-drain_start;counts=np.zeros(3,int);G=np.zeros_like(net.v);buckets=[[] for _ in range(3)];late=0;worker_cpu=0.
  for pos,(at,obj) in packets.items():
   worker_cpu+=obj['cpu'];qualification=at+(self.unit*.15*k if pos%3<2 and at>self.unit else 0)
   if qualification<=deadline:counts[pos//3]+=1;buckets[pos//3].append(obj['gradient'])
   else:late+=1
  for g,b in enumerate(buckets):
   if b:G+=np.mean(b,axis=0)/3
  return dict(initial_ids=[ids[p] for p in range(9) if p%3<2],reserve_ids=[ids[3*g+2] for g in np.flatnonzero(mask)],history=h,action=a,failure=bool(np.any(counts==0)),counts=counts,deadline=deadline,reserves=k,bytes_down=down,bytes_up=up,close_seconds=close_time,drain_seconds=drain,worker_cpu=worker_cpu,decision_seconds=decision_time,late=late,total_seconds=time.perf_counter()-started),G

def run_seed(seed,nplan=900,ncal=1800,T=120,unit=.004):
 done=OUT/f'seed_{seed}.json'
 if done.exists():return json.loads(done.read_text())
 system=System(seed,unit);net=Learner(system.d,seed,False);rows=[];audit=[];start=time.perf_counter()
 try:
  for phase,n in [(1,nplan),(2,ncal)]:
   w=worlds(n,np.random.SeedSequence([seed,phase,640]),'shared_shocks');arng=np.random.default_rng(np.random.SeedSequence([seed,phase,641]));records=[]
   if phase==2:
    plan=dict(h=np.array([x['history'] for x in audit]),action=np.array([x['action'] for x in audit]),failure=np.array([x['failure'] for x in audit]),counts=np.array([x['counts'] for x in audit]));p,q,_,_=table(plan);policies=[policy_lp(p,q,e)[0] for e in [.04,.06,.08,.10,.12,.14,.16,.20,.30]];rho,nu=envelope_logger(policies);plan_seconds=time.perf_counter()-planning_start
   for t in range(n):
    decision=(lambda h:int(arng.integers(17))) if phase==1 else (lambda h:int(draw_policy(rho,np.array([h]),arng)[0]));row,_=system.one(net,w,t,decision,phase);row.update(phase=phase,round=t);records.append(row)
   if phase==1:audit=records;planning_start=time.perf_counter()
   else:calrows=records
   print('TCP audit',seed,phase,n,'seconds',round(time.perf_counter()-start,1),flush=True)
  cal=dict(h=np.array([x['history'] for x in calrows]),action=np.array([x['action'] for x in calrows]),failure=np.array([x['failure'] for x in calrows]))
  t0=time.perf_counter();certs=[certify_thinned(pol,cal,rho,nu,DELTA/9,np.random.SeedSequence([seed,k,642])) for k,pol in enumerate(policies)];ok=[k for k,c in enumerate(certs) if c['upper']<=RISK];cost=[float(np.sum(p[:,None]*pol*COST)) for pol in policies]
  if ok:best=min(ok,key=lambda k:cost[k]);chosen=policies[best];cert=dict(status='nominally_certified',**certs[best])
  else:chosen=deterministic(np.where(COVERED,0,ACTIONS.index((4.,7))));cert=dict(status='uncertified_fallback',upper=1.)
  refresh=time.perf_counter()-t0
  for method,policy in [('long',fixed_policies()['long']),('reactive',fixed_policies()['reactive']),('envelope',chosen)]:
   net=Learner(system.d,seed,False);w=worlds(T,np.random.SeedSequence([seed,643]),'shared_shocks');prng=np.random.default_rng(np.random.SeedSequence([seed,644]));train=[]
   for t in range(T):
    row,G=system.one(net,w,t,lambda h:int(draw_policy(policy,np.array([h]),prng)[0]),3);net.v-=1.6*G;row.update(round=t,method=method,seed=seed);train.append(row)
   met,pred,rec=net.evaluate(system.d['Xt'],system.d['yt']);df=pd.DataFrame([{**x,'counts':json.dumps(x['counts'].tolist())} for x in train]);df.to_csv(OUT/f'rounds_{seed}_{method}.csv',index=False);np.savez_compressed(OUT/f'model_{seed}_{method}.npz',params=net.v,predictions=pred,class_recalls=rec)
   rows.append(dict(seed=seed,method=method,rounds=T,**met,failure=float(df.failure.mean()),wall=float(df.total_seconds.sum()),drain=float(df.drain_seconds.sum()),decision=float(df.decision_seconds.sum()),worker_cpu=float(df.worker_cpu.sum()),bytes=int(df.bytes_down.sum()+df.bytes_up.sum()),late=int(df.late.sum()),status=cert['status'] if method=='envelope' else 'baseline',upper=cert['upper'] if method=='envelope' else None));print('TCP train',seed,method,rows[-1]['failure'],flush=True)
  audit_all=audit+calrows;adf=pd.DataFrame([{**x,'counts':json.dumps(x['counts'].tolist())} for x in audit_all]);adf.to_csv(OUT/f'audit_{seed}.csv',index=False)
  result=dict(seed=seed,initialization=system.init,unit=unit,planning_worlds=nplan,certification_worlds=ncal,planning_seconds=plan_seconds,refresh_seconds=refresh,logger_acceptance=nu,audit_wall=float(adf.total_seconds.sum()),audit_bytes=int(adf.bytes_down.sum()+adf.bytes_up.sum()),certificate=cert,candidate_certificates=certs,policy=chosen.tolist(),logger=rho.tolist(),rows=rows)
  done.write_text(json.dumps(result,indent=2));return result
 finally:system.close()

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--pilot',action='store_true');a=p.parse_args()
 if a.pilot:
  s=System(991,.004);net=Learner(s.d,991,False);w=worlds(20,981,'shared_shocks');r=[]
  try:
   for t in range(20):row,_=s.one(net,w,t,lambda h:2,4);r.append({**row,'counts':row['counts'].tolist()})
  finally:s.close()
  (OUT/'runtime_pilot.json').write_text(json.dumps(r,indent=2));print('TCP pilot completed',flush=True)
 else:
  results=[run_seed(s) for s in range(5)];pd.DataFrame([row for result in results for row in result['rows']]).to_csv(OUT/'summary.csv',index=False);print('Completed dedicated CPU TCP panel',flush=True)
