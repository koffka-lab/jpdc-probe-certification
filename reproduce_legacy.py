"""Preserve supplied results; replay or rerun in a new destination."""
from pathlib import Path
import argparse,shutil,subprocess,sys,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['analysis','full'],default='analysis');p.add_argument('--destination',required=True);a=p.parse_args();source=Path(__file__).resolve().parent;dest=Path(a.destination).resolve()
if dest.exists():raise SystemExit('Destination already exists; choose a fresh directory to preserve earlier results.')
if source==dest or source in dest.parents:raise SystemExit('Choose a destination outside the supplied reproduction archive.')
dest.mkdir(parents=True)
for name in ['code','data','manuscript','figures']:
 shutil.copytree(source/name,dest/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.aux','*.log','*.out','*.spl','pdftex.map'))
if a.mode=='analysis':shutil.copytree(source/'results',dest/'results')
else:(dest/'results').mkdir()
commands=[]
if a.mode=='full':commands += [['outage_core.py'],['outage_learning.py','develop'],['outage_learning.py','main'],['outage_learning.py','envelope'],['outage_checks.py','calibration'],['outage_checks.py','network'],['outage_checks.py','controlled'],['outage_tcp.py','--pilot'],['outage_tcp.py']]
commands += [['outage_checks.py','structures'],['outage_tradeoffs.py'],['outage_analyze.py'],['outage_extra_checks.py']]
for command in commands:
 print('Running',*command,flush=True);subprocess.run([sys.executable,str(dest/'code'/command[0]),*command[1:]],cwd=dest,check=True)
checks={}
if a.mode=='analysis':
 for f in sorted((source/'manuscript/tables').glob('*.tex')):
  target=dest/'manuscript/tables'/f.name;assert f.read_bytes()==target.read_bytes(),f.name;checks[f.name]='identical'
report={'status':'PASS','mode':a.mode,'table_comparison':checks,'note':'Analysis replay verifies supplied models and records; full mode retrains. Timing-dependent TCP outcomes can change in full mode.'};(dest/'results/reproduction_check.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
