from pathlib import Path
import sys,json,hashlib,subprocess,tempfile,shutil
from unittest.mock import patch
import pandas as pd
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'code'));import confirmation as c
out=root/'results/confirmation'
base_csv={p.name:pd.read_csv(p) for p in out.glob('*.csv')}
base_tables={p.name:p.read_bytes() for p in (root/'manuscript/tables').glob('*.tex')}
regenerated=[]
for regime in c.REGIMES:
 with tempfile.TemporaryDirectory(prefix='jpdc_regenerate_') as tmp:
  dest=Path(tmp);(dest/'logs').mkdir();shutil.copy2(out/f'evaluation_{regime}.npz',dest)
  with patch.multiple(c,OUT=dest,LOG=dest/'logs'):c.execute(1000,regime)
  name=f'contract_{regime}_1000.json'
  assert json.loads((out/name).read_text())==json.loads((dest/name).read_text())
  regenerated.append(name)
for command in [('confirmation.py','--analysis'),('confirmation_early.py',),('confirmation_analysis.py',),('confirmation_physical_report.py',)]:
 subprocess.run([sys.executable,str(root/'code'/command[0]),*command[1:]],check=True,stdout=subprocess.DEVNULL)
for name,frame in base_csv.items():pd.testing.assert_frame_equal(frame,pd.read_csv(out/name),check_exact=True)
for name,data in base_tables.items():assert data==(root/'manuscript/tables'/name).read_bytes(),name
report=dict(status='PASS',regenerated_contracts=regenerated,comparison_rows=10920,unchanged_csv_files=sorted(base_csv),unchanged_tables=sorted(base_tables),scope='Two original contracts regenerated with corrected execution; all recorded comparisons and analysis replayed. Dataframe values and table bytes unchanged. No new empirical trials or physical reruns.')
(out/'minor_revision_regression.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
