import json,gzip
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import t,beta
P=Path(__file__).resolve().parent;files=sorted((P/'pure_records_1024').glob('*.gz'));assert len(files)==640
rows=[]
for f in files:
 z=json.load(gzip.open(f));e=z['contract']
 for m,r in z['runs'].items():rows.append(dict(index=z['index'],cell=e['cell'],C=e['C'],kind=e['kind'],quota=e['quota'],tariff=e['tariff'],prior=e['prior'][0],method=m,**{k:r[k] for k in ['success','admitted','reason','additional','optional','base','total','baseline_total','cpu','screen_cpu']}))
d=pd.DataFrame(rows);out=P/'pure_analysis_1024';out.mkdir(exist_ok=True);d.to_csv(out/'outcomes.csv',index=False);summary=d.groupby(['cell','method']).agg(n=('index','count'),success=('success','sum'),admitted=('admitted','sum'),additional=('additional','mean'),total=('total','mean'),cpu=('cpu','mean'),screen=('screen_cpu','mean')).reset_index();summary.to_csv(out/'summary.csv',index=False);d.groupby(['cell','method','reason']).size().rename('count').to_csv(out/'termination.csv')
strata={c:d[d.cell==c] for c in sorted(d.cell.unique())};strata['all']=d;strata['tight_feasible']=d[d.kind.isin(['baseline_shift','mixture_shift'])&(d.quota==192)];strata['supported']=d[(d.kind=='control')|(d.kind.isin(['baseline_shift','mixture_shift'])&(d.quota==1536))];contrasts=[]
for label,df in strata.items():
 x=df[df.method=='joint'].set_index('index')
 for comp in ['guard256','priced_marginal_pure','tuned','variance']:
  y=df[df.method==comp].set_index('index');n=len(x);q=t.ppf(1-.05/(2*(22 if comp in ['guard256','priced_marginal_pure'] else 1)),n-1);row=dict(stratum=label,comparator=comp,n=n,gained=int((x.success&~y.success).sum()),lost=int((~x.success&y.success).sum()))
  for metric in ['additional','total']:
   aa=x[metric];bb=y[metric];dd=aa-bb;ratio=aa.mean()/bb.mean();se=dd.std(ddof=1)/np.sqrt(n);rse=(aa-ratio*bb).std(ddof=1)/(np.sqrt(n)*bb.mean());row.update({metric+'_difference':float(dd.mean()),metric+'_lo':float(dd.mean()-q*se),metric+'_hi':float(dd.mean()+q*se),metric+'_saving':float(1-ratio),metric+'_saving_lo':float(1-ratio-q*rse),metric+'_saving_hi':float(1-ratio+q*rse)})
  contrasts.append(row)
pd.DataFrame(contrasts).to_csv(out/'contrasts.csv',index=False);success=[];loss=[]
for cell in sorted(d.cell.unique()):
 sub=d[d.cell==cell];n=80;x=sub[sub.method=='joint'].set_index('index')
 for m in ['joint','guard256','priced_marginal_pure','tuned','variance']:
  s=int(sub[sub.method==m].success.sum());success.append(dict(cell=cell,method=m,n=n,success=s,lower=float(beta.ppf(.05/4,s,n-s+1)) if s else 0.))
 for comp in ['guard256','priced_marginal_pure','tuned','variance']:
  y=sub[sub.method==comp].set_index('index');l=int((~x.success&y.success).sum());loss.append(dict(cell=cell,comparator=comp,lost=l,upper=float(beta.ppf(1-.05/8,l+1,n-l)) if l<n else 1.))
primary=[r for r in contrasts if r['comparator'] in ['guard256','priced_marginal_pure']];supported=[r for r in success if r['method']=='joint' and (r['cell'].startswith('control') or r['cell'] in ['baseline_shift_1536','mixture_shift_1536'])]
criteria=dict(tight_savings_at_least_15pct=all(r['additional_saving']>=.15 for r in primary if r['stratum']=='tight_feasible'),tight_adjusted_cost_intervals_negative=all(r['additional_hi']<0 for r in primary if r['stratum']=='tight_feasible'),no_additional_lost_replacements=all(r['lost']==0 for r in loss if r['comparator'] in ['guard256','priced_marginal_pure','variance']),supported_success_lower_above_90=all(r['lower']>.90 for r in supported),overall_adjusted_lifecycle_intervals_negative=all(r['total_hi']<0 for r in primary if r['stratum']=='all'))
r=dict(contracts=640,workflows=len(d),criteria=criteria,overall_pass=all(criteria.values()),success=success,loss=loss,contrasts=contrasts);(out/'analysis.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(criteria=criteria,overall_pass=all(criteria.values())),indent=2));print(summary.to_string(index=False))
