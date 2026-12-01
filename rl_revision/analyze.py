from pathlib import Path
import json,gzip,hashlib
import numpy as np,pandas as pd
from scipy.stats import t,beta
p=Path('rl_revision');meta=json.loads((p/'frozen_training.json').read_text());offline=meta['offline_seconds']/.002
raw=[json.loads(gzip.decompress(f.read_bytes())) for f in sorted((p/'confirmation').glob('*.gz'))];assert len(raw)==272
freeze=json.loads((p/'FREEZE.json').read_text())
for n,h in freeze['files'].items():assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h,n
rows=[];lost=[]
for d in raw:
 for method,z in d['evaluations'].items():
  if method=='fuzzy':continue
  z=dict(z)
  if method=='rl':
   used=len(d['states']) if z['stop'] is None else z['stop']+1
   extra=d['states'][used-1]['screen_cpu'] if used else 0
   z['cpu']+=extra;z['excess']+=extra/.002
   if z['success'] and d['L']*d['gain_lower']<z['optional']+z['cpu']/.002:
    raise AssertionError('Accounting repair changes replacement; requires explicit analysis')
  charge=offline/272 if method in ['rl','rl_screen'] else 0
  rows.append(dict(seed=d['seed'],panel=d['panel'],C=d['C'],L=d['L'],method=method,success=z['success'],optional=z['optional'],online_cpu=z['cpu'],offline_charge=charge,excess=z['excess']+charge,total=d['base']+d['L']*d['base_round']+z['excess']+charge,excess_per_round=(z['excess']+charge)/d['L'],stopped=z['stop'] is not None))
 if d['success'] and any(s['screen'] for s in d['states']):lost.append(d['seed'])
df=pd.DataFrame(rows);df.to_csv(p/'outcomes.csv',index=False);assert not lost
summary=[];contrasts=[]
for (panel,method),g in df.groupby(['panel','method']):
 n=len(g);s=int(g.success.sum());summary.append(dict(panel=panel,method=method,n=n,successes=s,success_lower=float(beta.ppf(.05/24,s,n-s+1)) if s else 0,additional=float((g.optional+g.online_cpu/.002+g.offline_charge).mean()),excess=float(g.excess.mean()),per_round=float(g.excess_per_round.mean()),total=float(g.total.mean())))
for panel,g in df.groupby('panel'):
 a=g[g.method=='rl_screen'].set_index('seed')
 for method,b in g.groupby('method'):
  if method=='rl_screen':continue
  b=b.set_index('seed');x=a.excess-b.excess;n=len(x);half=t.ppf(1-.05/42,n-1)*x.std(ddof=1)/np.sqrt(n);rng=np.random.default_rng(234);boot=x.values[rng.integers(0,n,(20000,n))].mean(1);gross=float((b.excess-a.excess+a.offline_charge-b.offline_charge).mean())
  contrasts.append(dict(panel=panel,comparator=method,difference=float(x.mean()),lower=float(x.mean()-half),upper=float(x.mean()+half),bootstrap_lower=float(np.quantile(boot,.025)),bootstrap_upper=float(np.quantile(boot,.975)),lost_replacements=int((b.success&~a.success).sum()),gained_replacements=int((a.success&~b.success).sum()),offline_break_even_uses=float(offline/gross) if gross>0 else None))
pd.DataFrame(summary).to_csv(p/'summary.csv',index=False);pd.DataFrame(contrasts).to_csv(p/'contrasts.csv',index=False)
report=dict(status='PASS',contracts=272,workflows=len(df),freeze_hashes='PASS',structural_screen_lost_successes=lost,offline_seconds=meta['offline_seconds'],offline_units=offline,summary=summary,contrasts=contrasts)
(p/'analysis.json').write_text(json.dumps(report,indent=2));print(pd.DataFrame(summary).to_string(index=False));print(pd.DataFrame(contrasts).to_string(index=False))
