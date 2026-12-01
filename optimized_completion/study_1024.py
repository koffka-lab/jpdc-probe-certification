"""Independent 1024-context follow-up; frozen after the larger-context diagnostic."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import json,gzip,hashlib,argparse
from pathlib import Path
from controller import run,Stream,np
from design import contract
P=Path(__file__).resolve().parent
for filename,sha in json.loads((P/'FOLLOWUP_1024_FREEZE.json').read_text())['sha256'].items():assert hashlib.sha256((P/filename).read_bytes()).hexdigest()==sha,filename
ap=argparse.ArgumentParser();ap.add_argument('--start',type=int,default=0);ap.add_argument('--stop',type=int,default=640);args=ap.parse_args();out=P/'records_1024';out.mkdir(exist_ok=True)
for i in range(args.start,args.stop):
 path=out/f'{i:04d}.json.gz'
 if path.exists():raise RuntimeError('Refusing to overwrite acquired outcome '+str(path))
 e=contract(i,reps=80,seed_base=6100000,contexts=1024);methods=['variance','tuned','priced_marginal','joint_tuned'];order=list(np.random.default_rng([e['seed'],901]).permutation(methods));stream=Stream(e);runs={m:run(e,m,stream) for m in order}
 path.write_bytes(gzip.compress(json.dumps(dict(index=i,contract=e,order=order,runs=runs)).encode()))
 print(i,e['cell'],{m:(r['success'],round(r['additional']),r['reason']) for m,r in runs.items()},flush=True)
