"""Persistent-queue qualification and service: no reset inside a complete mission."""
from pathlib import Path
import sys,json,time,gzip,random,hashlib,argparse,traceback
import numpy as np
from transport import Transport,request,TransportFailure
from controller import run
from bounds_core import upper
P=Path(__file__).resolve().parent

class WindowExpired(RuntimeError):pass
class Net(Transport):
 def get(self,c,i,start,n,stream=0,couple_actions=False):
  r=request(dict(cmd='get',c=int(c),i=int(i),start=int(start),n=int(n),seed=self.e['seed'],sizes=self.e['sizes'],mix=self.e['mix'][c],costs=self.e['costs'][c],unit=self.e['unit'],target=self.e['target'],stream=stream,window=self.e['window'],epoch_end=self.e['epoch_end']))
  r.update(c=int(c),i=int(i),start=int(start),n=int(n),stream=stream);self.calls.append(r)
  if not r.get('ok'):raise TransportFailure(r)
  if r.get('window_expired'):raise WindowExpired('qualification window expired; partial batch retained')
  return r['j'],r['k']
class Evidence:
 def __init__(self,net,baseline,epoch):self.net=net;self.baseline=baseline;self.epoch=epoch
 def get(self,c,i,start,n):
  if i==0 and start==0 and n==self.net.e['prior'][c]:return self.baseline[c]['j'],self.baseline[c]['k']
  return self.net.get(c,i,start,n,stream=self.epoch+1)
def environment(block,load,epoch_seconds=20):
 rng=random.Random(27012000+block);q=[rng.uniform(.18,.22),rng.uniform(.23,.27)]
 return dict(paths=4,C=2,seed=27013000+block,sizes=[1,4,32],mix=[[.15,.85-x,x] for x in q],unit=.016,target=.3,prior=[100,100],costs=[[16.,4.]]*2,weights=[.5,.5],L=6000,rate_mbit=32,delay_ms=.2,window=32,load=load,arrival_interval=.025 if load=='light' else .005,epoch_seconds=epoch_seconds,duration=2*epoch_seconds)
def nominal(calls,e):
 return sum(1+x['j']*(e['costs'][r['c']][x['action']]-1) for r in calls for x in r.get('rows',[]))
def workflow(e,method,quota):
 out=dict(method=method,quota=quota,epochs=[],success=False);net=None;tick=time.perf_counter()
 try:
  out['setup']=request(dict(cmd='setup',paths=4,rate_mbit=e['rate_mbit'],delay_ms=e['delay_ms']))
  e=dict(e,budget=quota*e['C'],epoch_end=e['epoch_seconds']);net=Net(e);out['begin']=net.begin
  if not net.begin.get('ok'):raise TransportFailure(net.begin)
  out['mission_start']=request(dict(e,cmd='mission_start'));out['startup_wall']=time.perf_counter()-tick
  for epoch in range(2):
   while True:
    status=request(dict(cmd='mission_status'))
    if status['elapsed']>=epoch*e['epoch_seconds']:break
    time.sleep(min(.25,epoch*e['epoch_seconds']-status['elapsed']))
   net.e['epoch_end']=(epoch+1)*e['epoch_seconds'];request(dict(cmd='mission_policy',epoch=epoch,success=False))
   start=time.perf_counter();first=len(net.calls);er=dict(epoch=epoch,started=status['elapsed'],success=False,admitted=False)
   try:
    baseline=[]
    for c in range(e['C']):
     net.get(c,0,0,e['prior'][c],stream=epoch+1);baseline.append(net.calls[-1])
    er['baseline_calls']=len(net.calls)-first;er['baseline_wall']=time.perf_counter()-start
    er['admitted']=bool(max(upper(np.array(e['prior']),np.array([x['k'] for x in baseline]),.04/6))<=.15)
    if method=='immediate':
     admitted=bool(max(upper(np.array(e['prior']),np.array([x['k'] for x in baseline]),.04/6))<=.15)
     er.update(admitted=admitted,reason='immediate' if admitted else 'baseline_failed',cpu=0,optional=0)
    else:er.update(run(e,method,Evidence(net,baseline,epoch)))
   except WindowExpired as ex:er.update(reason='qualification_window',error=str(ex))
   except Exception as ex:er.update(reason='execution_error',error=repr(ex),traceback=traceback.format_exc())
   er['qualification_wall']=time.perf_counter()-start
   er['calls']=net.calls[first:];er['nominal_total']=nominal(er['calls'],e)
   state=request(dict(cmd='mission_status'));er['certificate_passed']=er['success']
   if er['success'] and state['elapsed']>=(epoch+1)*e['epoch_seconds']:
    er['success']=False;er['reason']='evidence_expired'
   state=request(dict(cmd='mission_policy',epoch=epoch,success=er['success']));er['finished']=state['elapsed']
   er['snapshot']=net.snapshot()
   er['qualification_wall']=time.perf_counter()-start
   er['controller_accounted_wall']=max(0,er['qualification_wall']-sum(x.get('_host_rpc_wall',0) for x in er['calls']))
   out['epochs'].append(er)
  out['service']=request(dict(cmd='mission_finish'),timeout=60)['mission'];net.close();out['end']=net.end
  out['success']=all(x.get('success',False) for x in out['epochs']);out['complete']=True
 except Exception as ex:
  out.update(complete=False,error=repr(ex),traceback=traceback.format_exc())
  if net:
   out['calls_on_failure']=net.calls
   try:
    out['service']=request(dict(cmd='mission_finish'),timeout=60)['mission'];net.close();out['end']=net.end
   except Exception as x:out['cleanup_error']=repr(x)
 out['complete_job_wall']=time.perf_counter()-tick
 return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--pilot',action='store_true');ap.add_argument('--blocks',type=int,default=12);ap.add_argument('--pilot-start',type=int,default=9000);a=ap.parse_args()
 out=P/('pilots' if a.pilot else 'records');out.mkdir(exist_ok=True)
 if not a.pilot:
  freeze=json.loads((P/'FREEZE.json').read_text())
  for n,h in freeze['sha256'].items():assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h,n
 for block in ([a.pilot_start,a.pilot_start+1] if a.pilot else range(a.blocks)):
  dest=out/f'{block:03d}.json.gz'
  if dest.exists():raise RuntimeError('Refusing to replace completed block')
  e=environment(block,'light' if block%2==0 else 'busy');record=dict(block=block,e=e,runs=[])
  specs=[(q,m) for q in [96,6144] for m in ['joint','guard256','priced_marginal_pure']]+[(0,'immediate')]
  random.Random(27014000+block).shuffle(specs)
  if a.pilot:specs=[(96,'joint'),(6144,'joint'),(0,'immediate')]
  for quota,method in specs:
   r=workflow(e,method,quota);record['runs'].append(r)
   print(json.dumps(dict(block=block,load=e['load'],quota=quota,method=method,complete=r['complete'],reasons=[x.get('reason') for x in r['epochs']],success=[x.get('success') for x in r['epochs']],qualification=[round(x.get('qualification_wall',0),3) for x in r['epochs']],wall=round(r['complete_job_wall'],3),service=len(r.get('service',{}).get('rows',[])),error=r.get('error'))),flush=True)
   (out/f'{block:03d}.checkpoint.json').write_text(json.dumps(record))
  dest.write_bytes(gzip.compress(json.dumps(record).encode(),mtime=0))
if __name__=='__main__':main()
