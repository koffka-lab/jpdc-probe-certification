"""Frozen defensive-routing simulation; attacks are synthetic queue inputs."""
import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from pathlib import Path
import argparse,gzip,hashlib,json,time
import numpy as np
from acquisition import acquire
from network import *
P=Path(__file__).resolve().parent
METHODS=['joint','guard256','priced_marginal','skip_small','immediate']
def serial(x):
 if isinstance(x,np.ndarray):return x.tolist()
 if isinstance(x,np.generic):return x.item()
 raise TypeError(type(x).__name__)

def mission(e,method,quota):
 net=Network(e);rng=np.random.default_rng([91117,e['seed']]);draws=rng.random((HORIZON,3))
 routes=np.zeros(3,int);audits=[];events=[];delivered=failed=unserved=0;run=maxrun=0;cost=0.;traffic=0;target=None;admitted=False;expires=-1;epoch=0
 reasons={k:0 for k in ['initial','delivered','unreachable','overflow','deadline']};epochs=[];delay_sum=0.;candidate=None
 for t in range(HORIZON):
  phase=t//2000;pe=phase_environment(e,phase);c=int(draws[t,0]>=.5)
  if t%TTL==0:
   epoch+=1;assert epoch<=8
   candidate=1 if phase==1 else 0
   if target is not None:events.append(dict(t=t,event='invalidate',old=target,reason='expiry_or_security_configuration'))
   target=None;ledger=Ledger();r=acquire(pe,method,quota,ledger,candidate,epoch,TTL)
   audits.append(dict(t=t,phase=phase,**r));admitted=r['admitted'];expires=t+TTL
   target=candidate if r['success'] else None
   events.append(dict(t=t,event='qualified' if target is not None else 'fallback',candidate=candidate,phase=phase,reason=r['reason']))
  net.tick(t,c,pe)
  if not admitted:unserved+=1;run+=1;maxrun=max(maxrun,run);continue
  assert t<expires
  path=target if target is not None and draws[t,1]<.3 else 2
  j=int(draws[t,2]<pe['p'][c]);ok,why,delay=net.send(path,j)
  routes[path]+=1;cost+=1+j*(TARIFF[path]-1);traffic+=1+j*3*LANES[path];reasons[why]+=1
  delivered+=int(ok);failed+=int(not ok);run=0 if ok else run+1;maxrun=max(maxrun,run);delay_sum+=delay
  if t%1000==999:epochs.append(dict(t=t,phase=phase,queue=net.queue.tolist(),attack_nodes=int(net.attack.sum()),delivered=delivered,failed=failed,routes=routes.tolist()))
 assert delivered+failed+unserved==HORIZON
 baseline=sum(x['baseline_cost'] for x in audits);optional=sum(x['optional_cost'] for x in audits);cpu=sum(x['controller_seconds'] for x in audits)
 return dict(method=method,quota=quota,seed=e['seed'],delivered=delivered,failed=failed,unserved=unserved,routes=routes.tolist(),reasons=reasons,max_failure_run=maxrun,mean_continuation_delay=delay_sum/max(1,HORIZON-unserved),deployment_cost=cost,forwarding_copies=traffic,baseline_cost=baseline,optional_cost=optional,controller_seconds=cpu,total_cost=cost+baseline+optional+cpu,replacements=sum(x['success'] for x in audits),audits=audits,events=events,epochs=epochs,attack_load=net.attack_load,attack_overflow=net.overflow_load,max_queue=net.maxqueue,mean_total_queue=net.queue_sum/HORIZON,stale_uses=0)

def run_block(index,pilot):
 seed=(2912000 if pilot else 2931000)+index;law=['benign','congested','unreachable'][index%3];candidate=(index//3)%2;e=environment(seed,law,candidate)
 snapshots=[]
 for quota in [192,6144]:
  for method in METHODS:
   r=acquire(e,method,quota,Ledger(),candidate,1,4000);r.update(block=index,law=law,path=candidate,true_target_risk=float(np.max(.7*true_risk(e,2)+.3*true_risk(e,candidate))));snapshots.append(r)
 missions=[]
 if index<24 or pilot:
  for quota in [192,6144]:
   for method in METHODS:missions.append(mission(e,method,quota))
 return dict(block=index,pilot=pilot,environment=e,snapshots=snapshots,missions=missions)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--pilot',action='store_true');ap.add_argument('--blocks',type=int,default=48);args=ap.parse_args()
 if not args.pilot:
  for name,h in json.loads((P/'FREEZE.json').read_text())['sha256'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==h,name
 out=P/('pilot_records' if args.pilot else 'records');out.mkdir(exist_ok=True)
 for i in range(args.blocks):
  dest=out/f'{i:03d}.json.gz'
  if dest.exists():continue
  r=run_block(i,args.pilot);dest.write_bytes(gzip.compress(json.dumps(r,default=serial).encode(),mtime=0))
  print(i,r['environment']['law'],[(x['method'],x['quota'],x['success'],x['reason'],round(x['optional_cost'])) for x in r['snapshots']],flush=True)
if __name__=='__main__':main()
