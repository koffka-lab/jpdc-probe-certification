"""Reproduce the corrected scale-aware, full-acquisition study through 2048 contexts."""
from pathlib import Path
import argparse,shutil,subprocess,sys,os
p=argparse.ArgumentParser();p.add_argument('--destination',type=Path,required=True);p.add_argument('--mode',choices=['analysis','full'],default='analysis');args=p.parse_args()
root=Path(__file__).resolve().parent;out=args.destination.resolve()
if out.exists() and any(out.iterdir()):raise SystemExit('Choose an empty destination; evidence is never overwritten.')
(out/'code').mkdir(parents=True,exist_ok=True);(out/'figures').mkdir(exist_ok=True);(out/'results/scaling/analysis_v2').mkdir(parents=True,exist_ok=True)
for name in ['scalable_acquisition_v2.py','scalable_campaign_v2.py','scalable_search_checks_v2.py','scalable_benchmark_v2.py','scalable_analysis_v2.py','scalable_validate_v2.py','scalable_boundary_analysis_v2.py']:shutil.copy2(root/'code'/name,out/'code'/name)
for name in ['SCALING_V2_PROTOCOL.md','SCALING_V2_FREEZE.json']:shutil.copy2(root/name,out/name)
if args.mode=='analysis':
 shutil.copytree(root/'results/scaling/confirmation_v2',out/'results/scaling/confirmation_v2')
 for name in ['search_benchmark.csv','exhaustive_benchmark.csv']:shutil.copy2(root/'results/scaling/analysis_v2'/name,out/'results/scaling/analysis_v2'/name)
else:subprocess.run([sys.executable,str(out/'code/scalable_campaign_v2.py')],check=True)
for name in ['scalable_search_checks_v2.py','scalable_validate_v2.py','scalable_analysis_v2.py']:subprocess.run([sys.executable,str(out/'code'/name)],check=True)
if args.mode=='full':subprocess.run([sys.executable,str(out/'code/scalable_benchmark_v2.py')],check=True)
subprocess.run([sys.executable,str(out/'code/scalable_boundary_analysis_v2.py')],check=True)
print('Completed',args.mode,'in',out)
