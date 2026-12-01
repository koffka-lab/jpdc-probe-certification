"""Reproduce the extension in an isolated directory; never overwrite acquired evidence."""
from pathlib import Path
import argparse,json,hashlib,shutil,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['analysis','full'],default='analysis');p.add_argument('--destination',required=True);p.add_argument('--physical',action='store_true');a=p.parse_args();src=Path(__file__).resolve().parent;dst=Path(a.destination).resolve()
if dst.exists():raise SystemExit('Use a new destination so recorded evidence is not overwritten.')
freeze=json.loads((src/'REVISION2_FREEZE.json').read_text())
for name,h in freeze['sha256'].items():assert hashlib.sha256((src/name).read_bytes()).hexdigest()==h,name
dst.mkdir(parents=True);shutil.copytree(src/'code',dst/'code');(dst/'results').mkdir();(dst/'figures').mkdir();(dst/'manuscript').mkdir()
for name in ['REVISION2_FREEZE.json','REVISION2_PROTOCOL.md']:shutil.copy2(src/name,dst/name)
def run(name,*args):subprocess.run([sys.executable,str(dst/'code'/name),*args],check=True)
if a.mode=='analysis':shutil.copytree(src/'results/revision2',dst/'results/revision2')
else:
 for split in ['matched','resolution','domain']:run('acquisition_v2.py','--split',split)
run('acquisition_v2_analysis.py');run('acquisition_v2_validate.py');run('revision2_interface_checks.py')
if a.physical:
 if a.mode=='full':
  shutil.copytree(src/'data/expanded',dst/'data/expanded');run('acquisition_v2_physical.py')
 run('acquisition_v2_analysis.py','--physical');run('acquisition_v2_validate.py','--physical')
run('minor_revision_analysis.py', *(['--physical'] if a.physical else []))
print('Reproduction completed:',dst)
