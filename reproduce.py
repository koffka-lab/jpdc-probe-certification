"""Replay or rerun the major revision without overwriting supplied evidence."""
from pathlib import Path
import argparse,shutil,subprocess,sys,json
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['analysis','full'],default='analysis');p.add_argument('--destination',required=True);a=p.parse_args();source=Path(__file__).resolve().parent;dest=Path(a.destination).resolve()
if dest.exists():raise SystemExit('Choose a new destination; supplied evidence is never overwritten.')
if source==dest or source in dest.parents:raise SystemExit('Destination must be outside this archive.')
dest.mkdir(parents=True)
for name in ['code','data','manuscript','figures']:
 shutil.copytree(source/name,dest/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.aux','*.log','*.out','*.spl','pdftex.map'))
if a.mode=='analysis':shutil.copytree(source/'results',dest/'results')
else:
 (dest/'results').mkdir();shutil.copy2(source/'results/learning_rates.json',dest/'results/learning_rates.json')
for name in ['CONFIRMATION_PROTOCOL.md','CONFIRMATION_PROTOCOL.sha256','CONFIRMATION_AMENDMENTS.md']:
 shutil.copy2(source/name,dest/name)
commands=[]
if a.mode=='full':commands=[['revision_core.py'],['revision_data.py','check'],['revision_learning.py','main'],['revision_learning.py','cohorts'],['revision_learning.py','matched'],['revision_learning.py','variance'],['revision_audits.py'],['revision_lifecycle.py'],['revision_smooth.py'],['revision_tcp.py','--pilot'],['revision_tcp.py'],['revision_tcp.py','--stress'],['revision_tcp.py','--rich']]
if a.mode=='full':commands += [['acquisition_decision.py'],['acquisition_tcp.py'],['acquisition_model_transfer.py'],['acquisition_sensitivity.py']]
if a.mode=='full':commands += [['confirmation.py'],['confirmation_tcp.py']]
commands += [['revision_analysis.py'],['revision_verify.py'],['acquisition_decision.py','--analysis'],['acquisition_tcp.py','--analysis'],['acquisition_model_transfer.py','--analysis'],['acquisition_report.py'],['acquisition_validate.py']]
commands += [['confirmation.py','--analysis'],['confirmation_tcp.py','--analysis'],['confirmation_early.py'],['confirmation_budget_check.py'],['confirmation_analysis.py'],['confirmation_physical_report.py'],['confirmation_validate.py']]
for command in commands:
 print('Running',*command,flush=True);subprocess.run([sys.executable,str(dest/'code'/command[0]),*command[1:]],cwd=dest,check=True)
checks={}
if a.mode=='analysis':
 for f in sorted(list((source/'manuscript/tables').glob('revision_*.tex'))+list((source/'manuscript/tables').glob('acquisition_*.tex'))+list((source/'manuscript/tables').glob('confirmation_*.tex'))):
  assert f.read_bytes()==(dest/'manuscript/tables'/f.name).read_bytes(),f.name;checks[f.name]='identical'
report=dict(status='PASS',mode=a.mode,tables=checks,scope='Analysis replays supplied endpoints and records. Full reruns the major revision with frozen development-selected rates and prepared inputs; legacy diagnostics are separate. Physical timing and resulting admissions may change.');(dest/'results/revision/reproduction.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
