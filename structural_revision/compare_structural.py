"""Retrospective structural contrast; frozen source and outcomes remain unchanged.
Run after rl_revision/analyze.py from the supplement root.
"""
from pathlib import Path
import json
import pandas as pd
from scipy.stats import t
p=Path(__file__).resolve().parent
root=p.parent
df=pd.read_csv(root/'rl_revision/outcomes.csv');rows=[]
for panel,g in df.groupby('panel'):
 a=g[g.method=='screen'].set_index('seed');b=g[g.method=='variance'].set_index('seed');assert a.index.equals(b.index)
 x=a.excess-b.excess;ac=(a.optional+a.online_cpu/.002).mean();bc=(b.optional+b.online_cpu/.002).mean()
 half=t.ppf(1-.05/48,len(x)-1)*x.std(ddof=1)/len(x)**.5
 rows.append(dict(panel=panel,n=len(x),screen_success=int(a.success.sum()),variance_success=int(b.success.sum()),lost=int((b.success&~a.success).sum()),gained=int((a.success&~b.success).sum()),screen_additional=ac,variance_additional=bc,difference=x.mean(),lower=x.mean()-half,upper=x.mean()+half,acquisition_reduction_pct=100*(1-ac/bc),lifecycle_reduction_pct=-100*x.mean()/b.total.mean()))
assert all(row['lost']==row['gained']==0 for row in rows)
(p/'structural_comparison.json').write_text(json.dumps(rows,indent=2))
pd.DataFrame(rows).to_csv(p/'structural_comparison.csv',index=False)
print(pd.DataFrame(rows).to_string(index=False))
