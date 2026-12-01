from pathlib import Path
import json,time
from transport import request,Transport
P=Path(__file__).resolve().parent;allrows=[]
for paths in [4,8]:
 e=dict(paths=paths,C=2,seed=11946000+paths,sizes=[4*paths//4,32*paths//4,256*paths//4],mix=[[.15,.65,.20],[.15,.60,.25]],unit=.016,target=.3,prior=[200,200],costs=[[16.,4.]]*2,weights=[.5,.5],L=6000,rate_mbit=32,delay_ms=.2,window=32)
 setup=request(dict(cmd='setup',paths=paths,rate_mbit=e['rate_mbit'],delay_ms=e['delay_ms']));net=Transport(e)
 try:
  for c in range(2):net.get(c,0,0,8,stream=99)
  for c in range(2):
   for i in [0,1]:
    net.get(c,i,0,60);r=net.calls[-1];print(paths,c,i,'J',r['j']/r['n'],'risk',r['k']/r['n'],'seconds',r['wall']/r['n'],flush=True)
  net.close();record=dict(e=e,setup=setup,begin=net.begin,calls=net.calls,end=net.end)
  tx={p:r['tx_bytes']-net.begin['before'][p]['tx_bytes'] for p,r in net.end['counters'].items()};total=sum(tx.values());print('TX shares',paths,{p:round(100*v/total,2) for p,v in tx.items()},flush=True)
 except Exception as ex:
  record=dict(e=e,setup=setup,error=repr(ex),begin=net.begin,calls=net.calls)
  try:net.close();record['end']=net.end
  except Exception:pass
 allrows.append(record);(P/'pilot.json').write_text(json.dumps(allrows))
