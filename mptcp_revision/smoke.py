from host_rpc import request
import json
from pathlib import Path
P=Path(__file__).resolve().parent;rows=[]
for n in [4,8]:
 print('SETUP',request(dict(cmd='setup',paths=n)),flush=True)
 for mode in ['per_link','fail_primary']:
  x=request(dict(cmd='run',paths=n,protocol='mptcp',condition=mode,bytes=2097152));rows.append(x)
  (P/'smoke.json').write_text(json.dumps(rows,indent=2));print(json.dumps(x),flush=True)
