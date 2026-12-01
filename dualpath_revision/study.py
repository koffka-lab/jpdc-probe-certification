import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import sys,json,gzip,hashlib,time,argparse
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'optimized_completion'))
from pure_controller import run
from transport import DualPath,AuditStream,fingerprint,compatible,FRAME

def environment(block,mode):
    seed=9200000+block*10+mode;rng=np.random.default_rng(seed);C=8
    return dict(seed=seed,C=C,config_id=mode,p=rng.uniform(.65,.85,C).tolist(),
                b=rng.uniform(.02,.035,C).tolist(),q=rng.uniform(.16,.24,C).tolist(),
                shared=.5,costs=[[8.,2.]]*C,weights=[1/C]*C,prior=[1000]*C,target=.4)

def collect(net):
    for c in range(net.e['C']):net.get(c,0,0,net.e['prior'][c])
    return list(net.records)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--blocks',type=int,default=40);ap.add_argument('--smoke',action='store_true');a=ap.parse_args()
    if a.smoke:
        e=environment(999,0);n=DualPath(e)
        try:
            for c in range(2):
                for i in range(2):n.get(c,i,0,20)
            print(json.dumps(n.records))
        finally:n.close()
        return
    f=json.loads((P/'FREEZE.json').read_text())
    for name,sha in f['sha256'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==sha,name
    out=P/'records';out.mkdir(exist_ok=True)
    for block in range(a.blocks):
        dest=out/f'{block:03d}.json.gz'
        if dest.exists():raise RuntimeError('Refusing to overwrite acquired block')
        result=dict(block=block,epochs=[]);old=None
        for mode in [0,1]:
            e=environment(block,mode);net=DualPath(e)
            try:
                # These baseline observations are physical routine telemetry in
                # the warm epoch. The renewal epoch rejects this old cache and
                # acquires fresh observations in the changed configuration.
                stale_rejected=mode==1 and not compatible(old,e,2)
                if mode==1:assert stale_rejected
                baseline=collect(net);cache=dict(fingerprint=fingerprint(e),expires_epoch=2 if mode==0 else 4,records=baseline)
                assert compatible(cache,e,mode*2)
                epoch=dict(mode='routine' if mode==0 else 'renewal',environment=e,baseline=baseline,
                           startup=net.startup,stale_rejected=stale_rejected,fingerprint=fingerprint(e),runs=[])
                specs=[(q,m) for q in [192,3072] for m in ['guard256','priced_marginal_pure','joint']]
                order=np.random.default_rng([9209,block,mode]).permutation(len(specs));epoch['order']=[list(specs[i]) for i in order]
                for j in order:
                    quota,m=specs[j];env=dict(e,quota=quota,budget=float(quota*8),L=float(10*quota*8))
                    stream=AuditStream(net,baseline);tick=time.perf_counter();r=run(env,m,stream);wall=time.perf_counter()-tick
                    pb=sum(x['primary_bytes'] for x in stream.calls);bb=sum(x['backup_bytes'] for x in stream.calls)
                    assert pb+bb==round(FRAME*r['optional'])
                    r.update(quota=quota,wall=wall,calls=stream.calls,primary_bytes=pb,backup_bytes=bb,
                             worker_cpu=sum(x['worker_cpu'] for x in stream.calls))
                    epoch['runs'].append(r)
                    print(block,epoch['mode'],quota,m,r['success'],r['reason'],bb,round(wall,4),flush=True)
                old=cache;result['epochs'].append(epoch)
                (out/f'{block:03d}.checkpoint.json').write_text(json.dumps(result))
            finally:net.close()
        dest.write_bytes(gzip.compress(json.dumps(result).encode()))

if __name__=='__main__':main()
