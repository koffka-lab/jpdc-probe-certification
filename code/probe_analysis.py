"""Frozen-confirmation analysis. Analytic truth is used only after acquisition."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import t,beta
from audit_exact import exact
from audit_design import SETS,AOUT
ROOT=AOUT.parent.parent
OUT=AOUT/'analysis';OUT.mkdir(exist_ok=True)
EX={r:exact(r) for r in ['independent_groups','shared_shocks']}
NAMES={'design':'Probe design','direct_plausible':'Plausible direct','direct_best':'Empirical direct','direct65':'Conservative direct','variance':'Variance allocation','balanced':'Balanced','frozen65':'Frozen .65','frozen80':'Frozen .80','frozen90':'Frozen .90','reactive':'Reactive','probe':'Probe','direct_empirical':'Empirical direct','direct_target':'Exact-target direct'}
def lower(s,n,alpha):return float(beta.ppf(alpha,s,n-s+1)) if s else 0.
def contrast(x,seed):
 x=np.asarray(x,float);rng=np.random.default_rng(seed);boot=x[rng.integers(len(x),size=(50000,len(x)))].mean(1);h=t.ppf(1-.05/8,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
 return dict(n=len(x),mean=float(x.mean()),adjusted_lo=float(x.mean()-h),adjusted_hi=float(x.mean()+h),bootstrap_lo=float(np.quantile(boot,.025)),bootstrap_hi=float(np.quantile(boot,.975)))
def load(split):
 rows=[]
 for path in sorted((AOUT/split).glob('*.json')):
  d=json.loads(path.read_text());target='target' in d;a=np.full(2,d['target']) if target and d['success'] else np.zeros(2) if target else np.array(d['policy']);z=[EX[r] for r in SETS[d['case']]]
  wait=np.mean([(1-v)*q['wait_reactive']+v*q['wait_wait2'] for v,q in zip(a,z)]);risk=max((1-v)*q['risk_reactive']+v*q['risk_wait2'] for v,q in zip(a,z));row={k:v for k,v in d.items() if k not in ['trace','records','policy']};row.update(split=split,wait_exact=wait,risk_exact=risk,alpha0=a[0],alpha1=a[1]);row['total_exact']=d['acquisition']+d['L']*wait*d['admitted'];row['cost_per_round']=row['total_exact']/d['L'];row['cost_with_compute']=row['cost_per_round']+d['cpu_seconds']/.002/d['L'];rows.append(row)
 return pd.DataFrame(rows)
def main():
 end=pd.concat([load(s) for s in ['confirmation_reuse','confirmation_cold']],ignore_index=True);tar=pd.concat([load(s) for s in ['confirmation_target','confirmation_target_stress']],ignore_index=True)
 end.to_csv(OUT/'endpoints.csv',index=False);tar.to_csv(OUT/'target_endpoints.csv',index=False)
 summary=end.groupby(['split','case','L','method']).agg(n=('seed','size'),admissions=('admitted','sum'),total_per_round=('cost_per_round','mean'),compute_per_round=('cost_with_compute','mean'),acquisition=('acquisition','mean'),optional=('extra','mean'),deployment=('wait_exact','mean'),cpu=('cpu_seconds','mean'),risk_max=('risk_exact','max'),replacement=('alpha0',lambda x:sum(x>0))).reset_index();summary.to_csv(OUT/'end_summary.csv',index=False)
 ts=tar.groupby(['split','target','L','method']).agg(n=('seed','size'),admissions=('admitted','sum'),successes=('success','sum'),optional=('extra','mean'),historical=('base_paid','mean'),acquisition=('acquisition','mean'),cpu=('cpu_seconds','mean'),total_per_round=('cost_per_round','mean')).reset_index();ts['success_lower']=ts.apply(lambda x:lower(x.successes,x.n,.05/5),axis=1);ts['charged_optional_per_success']=ts.optional*ts.n/ts.successes.replace(0,np.nan);ts.to_csv(OUT/'target_summary.csv',index=False)
 pri=[]
 for i,case in enumerate(SETS):
  d=end[(end.split=='confirmation_reuse')&(end.case==case)&(end.L==60000)].pivot(index='seed',columns='method',values='cost_per_round');pri.append(dict(setting=case,metric='total_per_round',**contrast(d.design-d.direct_plausible,90001+i)))
 d=tar[tar.split=='confirmation_target'].pivot(index='seed',columns='method',values='extra');pri.append(dict(setting='target .20',metric='optional_waiting',**contrast(d.probe-d.direct_plausible,90004)));pd.DataFrame(pri).to_csv(OUT/'primary_contrasts.csv',index=False)
 ad=[]
 for (sp,case),d in end[(end.method=='reactive')&(end.L==60000)].groupby(['split','case']):ad.append(dict(split=sp,case=case,n=len(d),admitted=int(d.admitted.sum()),lower=lower(d.admitted.sum(),len(d),.05/6)))
 pd.DataFrame(ad).to_csv(OUT/'admission.csv',index=False)
 # Pareto front is retrospective, based on means, not a new selection rule.
 pareto=[]
 for key,d in summary.groupby(['split','case','L']):
  for _,r in d.iterrows():
   dominated=((d.acquisition<=r.acquisition)&(d.deployment<=r.deployment)&((d.acquisition<r.acquisition-1e-10)|(d.deployment<r.deployment-1e-10))).any();pareto.append(dict(split=key[0],case=key[1],L=key[2],method=r.method,on_front=not dominated,acquisition=r.acquisition,deployment=r.deployment))
 pd.DataFrame(pareto).to_csv(OUT/'pareto.csv',index=False)
 # Generate manuscript tables.
 m=ROOT/'manuscript';lines=[]
 for method in ['reactive','design','direct_plausible','direct_best','direct65','variance','balanced','frozen65','frozen80','frozen90']:
  r=summary[(summary.split=='confirmation_reuse')&(summary.L==60000)&(summary.method==method)].set_index('case');lines.append(NAMES[method]+' & '+' & '.join(f'{r.loc[c,"total_per_round"]:.4f}' for c in SETS)+r' \\')
 (m/'probe_end_table.tex').write_text('\n'.join(lines)+'\n')
 lines=[]
 for _,r in ts[ts.split=='confirmation_target'].iterrows():lines.append(f'{NAMES[r.method]} & {int(r.successes)}/{int(r.n)} & {r.success_lower:.3f} & {r.optional:,.1f} & {r.acquisition:,.1f} & {r.cpu:.3f}'+r' \\')
 (m/'probe_target_table.tex').write_text('\n'.join(lines)+'\n')
 print(summary[summary.L==60000].to_string(index=False));print(ts.to_string(index=False));print(pd.DataFrame(pri).to_string(index=False));print(ad)
if __name__=='__main__':main()
