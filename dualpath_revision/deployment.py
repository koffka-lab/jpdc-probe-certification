"""Independent measured target-usefulness diagnostic, all environments retained."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import json,gzip,time,hashlib
from pathlib import Path
import numpy as np
from study import environment
from transport import DualPath
P=Path(__file__).resolve().parent
def main():
    f=json.loads((P/'DEPLOYMENT_FREEZE.json').read_text())
    for x,sha in f['sha256'].items():assert hashlib.sha256((P/x).read_bytes()).hexdigest()==sha
    out=P/'deployments';out.mkdir(exist_ok=True)
    for block in range(40):
        dest=out/f'{block:03d}.json.gz'
        if dest.exists():raise RuntimeError('Refusing to overwrite deployment block')
        rows=[]
        for mode in [0,1]:
            e=environment(block,mode);e['seed']+=300000000
            net=DualPath(e)
            try:
                for pol in np.random.default_rng([9210,block,mode]).permutation(['reactive','target']).tolist():
                    first=len(net.records);tick=time.perf_counter()
                    for c in range(8):
                        n1=0 if pol=='reactive' else int(np.random.default_rng([9211,block,mode,c]).binomial(128,.4))
                        if 128-n1:net.get(c,0,0,128-n1)
                        if n1:net.get(c,1,0,n1)
                    calls=net.records[first:];rows.append(dict(block=block,mode=mode,policy=pol,rounds=1024,
                         wall=time.perf_counter()-tick,backup_bytes=sum(r['backup_bytes'] for r in calls),
                         primary_bytes=sum(r['primary_bytes'] for r in calls),failures=sum(r['k'] for r in calls),calls=calls))
            finally:net.close()
        dest.write_bytes(gzip.compress(json.dumps(rows).encode()));print(block,[(r['mode'],r['policy'],r['backup_bytes'],r['failures']) for r in rows],flush=True)
if __name__=='__main__':main()
