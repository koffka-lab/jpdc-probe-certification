from pathlib import Path
import gzip,json,pickle,numpy as np
from rl_live import run_live
p=Path('rl_revision');model=pickle.loads((p/'frozen_model.pkl').read_bytes());margin=json.loads((p/'frozen_training.json').read_text())['chosen']['rl'];records=[]
# Prespecified first four contracts from each retained stratum; no new tuning.
files=sorted((p/'confirmation').glob('*.gz'));by={}
for f in files:
 d=json.loads(gzip.decompress(f.read_bytes()));by.setdefault(d['panel'],[]).append(d)
for panel,ds in by.items():
 for d in ds[:4]:
  z=run_live(d['seed'],d['e'],d['L'],model,margin);old=d['evaluations']['rl_screen'];assert z['success']==old['success'];assert np.isclose(z['opt'],old['optional']);assert z['opt']<=.2*z['L']+1e-8
  if z['success']:assert z['L']*z['gain_lower']>=z['opt']+z['cpu']/.002
  records.append(dict(seed=d['seed'],panel=panel,success=z['success'],nominal_matches_prefix=True,cpu=z['cpu']))
(p/'live_validation.json').write_text(json.dumps(dict(status='PASS',contracts=len(records),records=records),indent=2));print('Live execution: matching stopping outcomes and nominal expenditure on',len(records),'contracts; all repayment checks pass')
