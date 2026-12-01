"""Replay or regenerate the scalable acquisition study in a fresh directory."""
from pathlib import Path
import argparse,shutil,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--destination',type=Path,required=True);p.add_argument('--mode',choices=['analysis','full'],default='analysis');args=p.parse_args()
root=Path(__file__).resolve().parent;out=args.destination.resolve()
if out.exists() and any(out.iterdir()):raise SystemExit('Choose an empty destination; acquired records are never overwritten.')
(out/'code').mkdir(parents=True,exist_ok=True);(out/'figures').mkdir(exist_ok=True);(out/'results/scaling/analysis').mkdir(parents=True,exist_ok=True)
for name in ['scalable_acquisition.py','scalable_campaign.py','scalable_search_checks.py','scalable_benchmark.py','scalable_benchmark_2048.py','scalable_benchmark_analysis.py','scalable_analysis.py','scalable_validate.py']:shutil.copy2(root/'code'/name,out/'code'/name)
for name in ['SCALING_PROTOCOL.md','SCALING_FREEZE.json','SCALING_2048_ADDENDUM.md']:shutil.copy2(root/name,out/name)
if args.mode=='analysis':
 shutil.copytree(root/'results/scaling/confirmation',out/'results/scaling/confirmation')
 for name in ['search_benchmark.csv','exhaustive_benchmark.csv','search_benchmark_2048.csv','search_2048_summary.json']:shutil.copy2(root/'results/scaling/analysis'/name,out/'results/scaling/analysis'/name)
else:subprocess.run([sys.executable,str(out/'code/scalable_campaign.py')],check=True)
for name in ['scalable_search_checks.py','scalable_validate.py','scalable_analysis.py']:subprocess.run([sys.executable,str(out/'code'/name)],check=True)
if args.mode=='full':
 for name in ['scalable_benchmark.py','scalable_benchmark_2048.py']:subprocess.run([sys.executable,str(out/'code'/name)],check=True)
subprocess.run([sys.executable,str(out/'code/scalable_benchmark_analysis.py')],check=True)
print('Completed',args.mode,'in',out)
