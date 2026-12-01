import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import json,gzip,argparse,hashlib
from pathlib import Path
from controller import run,Stream,METHODS,np
from design import contract
ap=argparse.ArgumentParser();ap.add_argument('--scaling',action='store_true');ap.add_argument('--start',type=int,default=0);ap.add_argument('--stop',type=int);args=ap.parse_args()
root=Path(__file__).resolve().parent
freeze=json.loads((root/'FREEZE.json').read_text())
for name,sha in freeze['sha256'].items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha,name
out=root/('scaling_records' if args.scaling else 'records');out.mkdir(exist_ok=True)
stop=args.stop if args.stop is not None else 256 if args.scaling else 960
for i in range(args.start,stop):
 path=out/f'{i:04d}.json.gz'
 if path.exists():raise RuntimeError('Refusing to overwrite acquired outcome '+str(path))
 e=contract(i%128,reps=16,seed_base=5100000+10000*(i//128),contexts=[512,2048][i//128]) if args.scaling else contract(i)
 methods=['variance','tuned','priced_marginal','joint_tuned'] if args.scaling else METHODS
 order=list(np.random.default_rng([e['seed'],901]).permutation(methods));stream=Stream(e);runs={m:run(e,m,stream) for m in order}
 path.write_bytes(gzip.compress(json.dumps(dict(index=i,contract=e,order=order,runs=runs)).encode()))
 print(i,e['cell'],e['C'],{m:(r['success'],round(r['additional']),r['reason']) for m,r in runs.items()},flush=True)
