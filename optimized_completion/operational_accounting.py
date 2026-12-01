"""Charge deployment only after common baseline admission.

The frozen paired cost difference is unchanged: removing the identical unused
reactive reference charge changes levels, not any paired contrast. Failed
acquisition expenditure remains in the numerator and success requirements stay.
"""
from pathlib import Path
import json
import numpy as np,pandas as pd
from scipy.stats import t
P=Path(__file__).resolve().parent;d=pd.read_csv(P/'pure_analysis_1024/outcomes.csv')
d['completed_total']=d.total-(~d.admitted)*(d.baseline_total-d.base)
d['completed_rounds']=d.admitted*d.quota*d.C*10
d.to_csv(P/'pure_analysis_1024/operational_outcomes.csv',index=False)
out=[];maxerror=0.
for label,df in [('all',d),('tight_feasible',d[d.kind.isin(['baseline_shift','mixture_shift'])&(d.quota==192)])]:
 x=df[df.method=='joint'].set_index('index')
 for method in ['guard256','priced_marginal_pure','tuned','variance']:
  y=df[df.method==method].set_index('index');assert np.array_equal(x.admitted,y.admitted);assert np.array_equal(x.completed_rounds,y.completed_rounds)
  dd=x.completed_total-y.completed_total;old=x.total-y.total;error=float(np.max(np.abs(dd-old)));maxerror=max(maxerror,error);assert error<1e-6
  rounds=x.completed_rounds;theta=dd.mean()/rounds.mean();q=t.ppf(1-.05/(2*(22 if method in ['guard256','priced_marginal_pure'] else 1)),len(x)-1);se=(dd-theta*rounds).std(ddof=1)/(np.sqrt(len(x))*rounds.mean())
  out.append(dict(stratum=label,comparator=method,successfully_admitted=int(x.admitted.sum()),contracts=len(x),joint_cost_per_completed_round=float(x.completed_total.sum()/rounds.sum()),comparator_cost_per_completed_round=float(y.completed_total.sum()/rounds.sum()),difference_per_completed_round=float(theta),difference_lower=float(theta-q*se),difference_upper=float(theta+q*se),lifecycle_saving=float(1-x.completed_total.mean()/y.completed_total.mean()),mean_joint_lifecycle=float(x.completed_total.mean()),mean_comparator_lifecycle=float(y.completed_total.mean())))
r=dict(status='PASS',description='Admission-aware cost accounting; all failed acquisition is charged, unperformed deployment is not charged. Same baseline-admission events make every frozen paired lifecycle difference invariant.',maximum_paired_difference_change=maxerror,comparisons=out)
(P/'operational_accounting.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
