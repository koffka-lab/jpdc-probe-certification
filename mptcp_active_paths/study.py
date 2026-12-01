"""Frozen confirmation over four actively used MPTCP paths."""
from pathlib import Path
import json,time,random,hashlib,gzip,traceback,argparse
from transport import Transport,TransportFailure,request,AuditStream
from controller import run
P=Path(__file__).resolve().parent
def environment(block,paths):
 seed=14946000+100*block+paths;r=random.Random(seed);q=[r.uniform(.18,.22),r.uniform(.23,.27)]
 return dict(paths=paths,C=2,seed=seed,sizes=[4,32,256],mix=[[.15,.85-x,x] for x in q],unit=.016,target=.3,prior=[100,100],costs=[[16.,4.]]*2,weights=[.5,.5],L=6000,rate_mbit=32,delay_ms=.2,window=32)
def fingerprint(e):
 keys=['paths','C','sizes','unit','target','costs','rate_mbit','delay_ms','window']
 return hashlib.sha256(json.dumps({k:e[k] for k in keys},sort_keys=True).encode()).hexdigest()
def warm(net):
 for c in range(2):net.get(c,0,0,8,stream=99)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--smoke',action='store_true');a=ap.parse_args()
 if not a.smoke:
  for n,h in json.loads((P/'FREEZE.json').read_text())['sha256'].items():assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h,n
 out=P/('smoke_records' if a.smoke else 'records');out.mkdir(exist_ok=True)
 old=None
 for block in ([999] if a.smoke else range(40)):
  dest=out/f'{block:03d}.json.gz'
  if dest.exists():raise RuntimeError('Refusing to overwrite a completed block')
  rng=random.Random(15970000+block);counts=[4];rng.shuffle(counts);record=dict(block=block,epochs=[])
  for paths in counts:
   e=environment(block,paths);tick=time.perf_counter();setup=request(dict(cmd='setup',paths=paths,rate_mbit=e['rate_mbit'],delay_ms=e['delay_ms']));setup['host_total']=time.perf_counter()-tick
   epoch=dict(e=e,setup=setup,fingerprint=fingerprint(e),stale_rejected=old is not None and (old['fingerprint']!=fingerprint(e) or old['epoch']!=block),runs=[])
   old=dict(fingerprint=fingerprint(e),epoch=block)
   t=time.perf_counter();net=None
   try:
    net=Transport(e);warm(net);base=[]
    for c in range(2):net.get(c,0,0,e['prior'][c]);base.append(net.calls[-1])
    net.close();epoch['baseline']=dict(begin=net.begin,calls=net.calls,end=net.end,host_total=time.perf_counter()-t)
   except Exception as ex:
    epoch['baseline_error']=dict(error=repr(ex),record=getattr(ex,'record',None),traceback=traceback.format_exc(),host_total=time.perf_counter()-t)
    if net:
     try:net.close();epoch['baseline_error']['calls']=net.calls;epoch['baseline_error']['end']=net.end
     except Exception:pass
    record['epochs'].append(epoch);continue
   (out/f'{block:03d}.checkpoint.json').write_text(json.dumps(record|dict(epochs=record['epochs']+[epoch])))
   specs=[(q,m) for q in [96,6144] for m in ['guard256','priced_marginal_pure','joint']]+[(0,'immediate')]
   rng.shuffle(specs)
   if a.smoke:specs=[(96,'joint'),(6144,'joint'),(0,'immediate')]
   for quota,method in specs:
    env=dict(e,quota=quota,budget=quota*2);net=None;start=time.perf_counter();r=dict(method=method,quota=quota,success=False,admitted=False)
    try:
     net=Transport(env);warm(net);r['begin']=net.begin;r['warmup']=list(net.calls)
     if method=='immediate':
      # Same baseline admission rule, with no optional acquisition.
      from bounds_core import upper
      import numpy as np
      admitted=bool(max(upper(np.array(e['prior']),np.array([x['k'] for x in base]),.04/6))<=.15)
      r.update(admitted=admitted,reason='immediate',optional=0.,cpu=0.)
     else:
      stream=AuditStream(net,base);x=run(env,method,stream);r.update(x);r['calls']=stream.calls
     r['acquisition_snapshot']=net.snapshot();r['acquisition_wall']=time.perf_counter()-start
     deploy_start=len(net.calls);policy=2 if r['success'] else 0
     for c in rng.sample([0,1],2):net.get(c,policy,0,64,stream=200,couple_actions=True)
     r['deployment']=net.calls[deploy_start:];net.close();r['end']=net.end;r['complete_job_wall']=time.perf_counter()-start
    except Exception as ex:
     r.update(success=False,reason='transport_failure',error=repr(ex),failure_record=getattr(ex,'record',None),traceback=traceback.format_exc())
     if net:
      r['all_calls_on_failure']=net.calls
      try:net.close();r['end']=net.end
      except Exception as cleanup:r['cleanup_error']=repr(cleanup)
     r['complete_job_wall']=time.perf_counter()-start
    epoch['runs'].append(r)
    print(block,paths,quota,method,r['success'],r.get('reason'),round(r.get('acquisition_wall',0),3),round(r['complete_job_wall'],3),flush=True)
    (out/f'{block:03d}.checkpoint.json').write_text(json.dumps(record|dict(epochs=record['epochs']+[epoch])))
   record['epochs'].append(epoch)
  dest.write_bytes(gzip.compress(json.dumps(record).encode()))
if __name__=='__main__':main()
