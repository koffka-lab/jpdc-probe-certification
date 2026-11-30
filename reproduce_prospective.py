"""Run prospective analysis or regenerate confirmation in a new, isolated folder."""
from pathlib import Path
import argparse,shutil,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['analysis','full'],default='analysis');p.add_argument('--destination',required=True);a=p.parse_args();src=Path(__file__).resolve().parent;dst=Path(a.destination).resolve()
if dst.exists():raise SystemExit('Use a new destination to preserve existing evidence.')
dst.mkdir(parents=True);shutil.copytree(src/'code',dst/'code');shutil.copytree(src/'manuscript',dst/'manuscript');(dst/'figures').mkdir();(dst/'results').mkdir()
if a.mode=='analysis':shutil.copytree(src/'results/prospective',dst/'results/prospective')
else:
 shutil.copytree(src/'data/expanded',dst/'data/expanded')
 subprocess.run([sys.executable,str(dst/'code/prospective.py'),'--split','confirmation','--start','3000','--count','60'],check=True)
for script,args in [('prospective_analysis.py',[]),('prospective_validate.py',['confirmation']),('prospective_validate.py',['--stress'])]:subprocess.run([sys.executable,str(dst/'code'/script),*args],check=True)
if a.mode=='full':
 subprocess.run([sys.executable,str(dst/'code/prospective_tcp.py')],check=True)
 subprocess.run([sys.executable,str(dst/'code/prospective_lookup.py')],check=True)
print('Completed',a.mode,'prospective reproduction in',dst)
