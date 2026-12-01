from pathlib import Path
import json,random,hashlib,time
from host_rpc import request
P=Path(__file__).resolve().parent
f=json.loads((P/'FREEZE.json').read_text())
for name,digest in f['sha256'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==digest,name
out=P/'records';out.mkdir(exist_ok=True)
for block in range(8):
 dest=out/f'{block:03d}.json'
 if dest.exists():raise RuntimeError('Refusing to overwrite an acquired block')
 rng=random.Random(9310000+block);counts=[1,2,4,8];rng.shuffle(counts);rows=[];topologies=[]
 for n in counts:
  topologies.append(request(dict(cmd='setup',paths=n)))
  specs=[(p,c) for p in ['tcp','mptcp'] for c in ['per_link','fixed_total','fail_primary']];rng.shuffle(specs)
  for proto,cond in specs:
   tick=time.perf_counter();r=request(dict(cmd='run',paths=n,protocol=proto,condition=cond,bytes=1048576))
   r.update(block=block,host_elapsed_seconds=time.perf_counter()-tick);rows.append(r)
   print(block,n,proto,cond,r['success'],round(r['transfer_seconds'],4),r.get('before_info',{}).get('subflows'),flush=True)
   (out/f'{block:03d}.checkpoint.json').write_text(json.dumps(dict(block=block,topologies=topologies,rows=rows),indent=2))
 dest.write_text(json.dumps(dict(block=block,topologies=topologies,rows=rows),indent=2))
