"""Conservative post-design sensitivity for five recorded confirmation studies.

This does not change the frozen primary analysis or its decision criteria.
"""
from pathlib import Path
import json
import numpy as np,pandas as pd
from scipy.stats import t,beta
P=Path(__file__).resolve().parent;d=pd.read_csv(P/'pure_analysis_1024/outcomes.csv');comparisons=[]
for label,df in [('tight_feasible',d[d.kind.isin(['baseline_shift','mixture_shift'])&(d.quota==192)]),('all',d)]:
 x=df[df.method=='joint'].set_index('index')
 for method in ['guard256','priced_marginal_pure']:
  y=df[df.method==method].set_index('index');q=t.ppf(1-.05/(2*22*5),len(x)-1)
  for metric in ['additional','total']:
   a=x[metric]-y[metric];se=a.std(ddof=1)/np.sqrt(len(a));comparisons.append(dict(stratum=label,comparator=method,metric=metric,mean=float(a.mean()),lower=float(a.mean()-q*se),upper=float(a.mean()+q*se)))
success=[]
for cell in ['control_192','control_1536','baseline_shift_1536','mixture_shift_1536']:
 a=d[(d.cell==cell)&(d.method=='joint')];n=len(a);k=int(a.success.sum());success.append(dict(cell=cell,n=n,replacements=k,lower=float(beta.ppf(.05/(4*5),k,n-k+1)) if k else 0.))
r=dict(label='Post-design conservative sensitivity, not a changed frozen criterion',confirmation_populations=['completion_confirmation','threshold_shift','optimized_completion primary','optimized_completion hybrid 1024','optimized_completion pure 1024'],cost_allocation='.05/(22*5) per endpoint',success_allocation='.05/(4*5)',contrasts=comparisons,success=success,all_displayed_cost_upper_negative=all(x['upper']<0 for x in comparisons),all_success_lower_above_90=all(x['lower']>.90 for x in success))
(P/'selection_sensitivity.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
