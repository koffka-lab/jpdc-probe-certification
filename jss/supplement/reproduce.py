"""CPU-only reproduction in a new working directory. Never edit the archived reference."""
from pathlib import Path
import sys, shutil, os, subprocess as sp, argparse, json, hashlib
from tempfile import TemporaryDirectory
import numpy as np
if not __debug__: raise SystemExit('Do not use Python -O')
base=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--legacy',type=Path,help='directory holding the three archived input ZIPs')
ap.add_argument('--out',type=Path,help='new, non-existing folder outside this study')
ap.add_argument('--quick',action='store_true',help='verify saved blocks instead of rerunning all generators')
ap.add_argument('--libraries',nargs=4,type=Path,help='optional original SQLite 3.36.0, 3.46.1, 3.47.2 and 3.51.2 libraries in that order')
ap.add_argument('--cpython-raw',type=Path,help='optional directory of 18 pinned upstream JSON files')
ap.add_argument('--webp',nargs='*',type=Path,help='remeasure WebP using default locations or the three specified libraries in version order')
args=ap.parse_args()
if args.webp is not None and len(args.webp) not in (0,3):ap.error('--webp expects zero or three paths')
env=os.environ.copy()
env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
def check(ok,where):
    if not ok:raise RuntimeError(where)
def cmd(*parts):
    print('Executing',*parts,flush=True)
    sp.run([sys.executable,*map(str,parts)],check=True,cwd=work,env=env)
def compare(name):
    a,b=base/name,work/name
    if name.endswith('.npz'):
        with np.load(a) as x,np.load(b) as y:
            check(x.files==y.files and all(np.array_equal(x[k],y[k]) for k in x.files),name)
    elif name.endswith('.csv'):
        import pandas as pd
        pd.testing.assert_frame_equal(pd.read_csv(a),pd.read_csv(b),check_exact=False,rtol=1e-8,atol=1e-9)
    elif name.endswith('.json'):
        x,y=map(lambda f:json.loads(f.read_text()),(a,b))
        for k in ('max_error','max_absolute_parameter_difference'):
            if k in x:check(y.pop(k)<1e-10,k);x.pop(k)
        check(x==y,name)
    print('Compared',name)
if (base/'SHA256SUMS').exists():
    for line in (base/'SHA256SUMS').read_text().splitlines():
        sha,name=line.split('  ',1)
        check(hashlib.sha256((base/name).read_bytes()).hexdigest()==sha,name)
    print('Supplement file hashes matched')
with TemporaryDirectory() as tmp:
    root=args.out.resolve() if args.out else Path(tmp)/'work'
    check(not root.exists() and base not in root.parents and root!=base,'choose an unused output path outside supplement')
    work=root/'supplement'
    shutil.copytree(base,work,ignore=shutil.ignore_patterns('*.so','__pycache__','observations.csv'))
    if args.libraries:
        libs=[str(p.resolve()) for p in args.libraries]
        cmd('releases/measure.py','--libraries',*libs,'--out',root/'fresh_sql')
        cmd('planner/planner.py','--libraries',*libs,'--out',root/'fresh_planner')
    else:
        cmd('planner/planner.py')
        print('Checking saved SQL records. Supply --libraries for a live rebuild of both SQL panels.')
    cmd('external/verify.py',*(['--raw',args.cpython_raw.resolve()] if args.cpython_raw else []))
    cmd('external/transfer.py')
    cmd('external/cache_check.py')
    cmd('releases/prefix.py')
    cmd('releases/spare.py')
    # Numerical release checks are inexpensive enough to include in the short run.
    # Keep the original timing files for time attribution.
    saved=['controller.csv','switch_controller.csv']
    for n in saved: (work/'releases'/n).unlink()
    for name in ('evaluate','switch','confirm'):
        cmd('releases/'+name+'.py')
    for n in saved:
        (work/'releases'/n).rename(root/('fresh_'+n))
        shutil.copyfile(base/'releases'/n,work/'releases'/n)
    cmd('releases/summarise.py')
    cmd('releases/extra.py')
    cmd('releases/case_mix.py')
    cmd('releases/audit.py','--all')
    cmd('releases/switch_audit.py')
    for name in ['trace_24.npz','trace_48.npz','trace_96.npz','confirmation.npz','confirmation.csv',
                 'switch_24.npz','switch_48.npz','switch_96.npz','summary.csv','differences.csv','layouts.csv',
                 'risk.csv','time_summary.csv','switch_summary.csv','switch_contrasts.csv','switch_layouts.csv',
                 'switch_time.csv','paths.csv','case_mix.csv']:
        compare('releases/'+name)
    if args.webp is not None:
        cmd('decision/measure.py','--check',*(['--libraries',*[p.resolve() for p in args.webp]] if args.webp else []))
    cmd('decision/audit_codec.py')
    cmd('decision/sensitivity.py','--check')
    cmd('flexible/study.py','--check')
    cmd('flexible/witness.py','--check')
    cmd('stress/stress.py')
    cmd('decision/queues.py')
    cmd('decision/audit.py',*(() if args.quick else ('--all',)))
    cmd('decision/practice.py',*(['--quick'] if args.quick else []))
    cmd('decision/robustness.py')
    cmd('decision/economics.py')
    cmd('decision/pairs.py')
    cmd('decision/power.py')
    compare('decision/pairwise.csv')
    compare('decision/power.csv')
    for name in ('sql.npz','webp.npz','sql_summary.csv','webp_summary.csv','sql_paired.csv','webp_paired.csv',
                 'robustness.npz','robustness.csv','incremental.csv','boundary.csv'):
        compare('decision/'+name)
    cmd('cases/verify.py',*(() if args.quick else ('--replay',)))
    if not args.quick:
        for name in ('results','oracle/oracle.csv','robust/blocks.npz','robust/summary.csv','robust/differences.csv'):
            f=work/name
            if f.is_dir():shutil.rmtree(f)
            else:f.unlink()
        for name in ('experiment.py','analyze.py','adaptive.py','robust/multi.py'):
            cmd(name)
    cmd('oracle/oracle.py')
    for name in ('primary_audit.py','direct_audit.py','verify.py','robust/verify.py','lifetime.py','plots.py'):
        cmd(name)
    if args.legacy:cmd('legacy/recheck.py',args.legacy.resolve())
    else:print('Legacy ledger check omitted. Supply --legacy to repeat the independent archive analysis.')
    for name in ['oracle/oracle.csv','robust/blocks.npz','robust/summary.csv','robust/differences.csv']:
        compare(name)
    for f in sorted((base/'results').iterdir()):
        if f.name not in ('timing.csv','overhead.csv'):compare('results/'+f.name)
    print('PASS. Measured timing, timing-derived overhead and PDF bytes are machine dependent.')
    if args.out:print('New run at',root)
