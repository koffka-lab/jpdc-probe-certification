"""Frozen 12-block execution feasibility study. Existing controllers unchanged."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import sys,time,json,gzip,hashlib
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'optimized_completion'))
from design import contract
from pure_controller import run
from live_tcp import Network,LiveStream,FRAME,RATE

def main():
    freeze=json.loads((P/'FREEZE.json').read_text())
    for name,sha in freeze['sha256'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==sha,name
    out=P/'records';out.mkdir(exist_ok=True)
    for block in range(12):
        dest=out/f'{block:02d}.json.gz'
        if dest.exists():raise RuntimeError('Refusing to overwrite an acquired block')
        e=contract(4,reps=1,seed_base=8800000+block*100,contexts=8)
        e['prior']=[1000]*8;e['costs']=[[8.,2.]]*8
        net=Network(e);record=dict(block=block,environment=e,startup=net.startup,runs=[],frame_bytes=FRAME,rate=RATE)
        try:
            for c in range(8):net.get(c,0,0,1000)
            baseline=[dict(x) for x in net.records];record['baseline']=baseline
            (out/f'{block:02d}.checkpoint.json').write_text(json.dumps(record))
            specs=[(quota,m) for quota in [192,1536] for m in ['guard256','priced_marginal_pure','joint']]
            order=np.random.default_rng([8811,block]).permutation(len(specs));record['order']=[list(specs[i]) for i in order]
            for j in order:
                quota,m=specs[j];env=dict(e,quota=quota,budget=float(quota*8),L=float(10*quota*8))
                stream=LiveStream(net,baseline);tick=time.perf_counter();r=run(env,m,stream);wall=time.perf_counter()-tick
                calls=[x for x in stream.calls if not x['reused_baseline']]
                r.update(quota=quota,execution_wall=wall,optional_bytes=sum(x['bytes'] for x in calls),
                         optional_worker_cpu=sum(x['worker_cpu'] for x in calls),calls=calls,
                         baseline_wall=sum(x['wall'] for x in baseline),baseline_bytes=sum(x['bytes'] for x in baseline),
                         fresh_acquisition_wall=wall+sum(x['wall'] for x in baseline)+net.startup)
                assert r['optional_bytes']==round(r['optional']*FRAME)
                record['runs'].append(r)
                (out/f'{block:02d}.checkpoint.json').write_text(json.dumps(record,default=lambda y:y.item() if isinstance(y,np.generic) else y))
                print(block,quota,m,r['success'],r['reason'],round(wall,4),r['optional_bytes'],flush=True)
            dest.write_bytes(gzip.compress(json.dumps(record,default=lambda y:y.item() if isinstance(y,np.generic) else y).encode()))
        finally:net.close()

if __name__=='__main__':main()
