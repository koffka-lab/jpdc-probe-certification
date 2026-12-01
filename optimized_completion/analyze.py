"""Frozen primary analysis. All independent contracts and unsuccessful outcomes retained."""
import json,gzip,argparse
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import t,beta
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--scaling',action='store_true');args=ap.parse_args()
folder='scaling_records' if args.scaling else 'records';files=sorted((P/folder).glob('*.json.gz'));assert len(files)==(256 if args.scaling else 960)
rows=[]
for f in files:
 z=json.load(gzip.open(f));e=z['contract']
 for m,r in z['runs'].items():rows.append(dict(index=z['index'],cell=e['cell'],C=e['C'],tariff=e['tariff'],prior=e['prior'][0],kind=e['kind'],quota=e['quota'],method=m,**{k:r[k] for k in ['success','admitted','reason','optional','additional','base','total','baseline_total','cpu','screen_cpu','plan_cpu','gain']}))
d=pd.DataFrame(rows);out=P/('scaling_analysis' if args.scaling else 'analysis');out.mkdir(exist_ok=True);d.to_csv(out/'outcomes.csv',index=False)
summary=d.groupby((['C'] if args.scaling else [])+['cell','method']).agg(n=('index','count'),admitted=('admitted','sum'),replacements=('success','sum'),additional=('additional','mean'),total=('total','mean'),screen_seconds=('screen_cpu','mean'),controller_seconds=('cpu','mean')).reset_index();summary.to_csv(out/'summary.csv',index=False)
d.groupby(['cell','method','reason']).size().rename('count').to_csv(out/'termination.csv')
for factor in ['C','tariff','prior']:d.groupby([factor,'method']).agg(n=('index','count'),success=('success','sum'),additional=('additional','mean'),total=('total','mean')).to_csv(out/f'by_{factor}.csv')
if args.scaling:print(summary.to_string(index=False));raise SystemExit
primary=['tuned','guard256','priced_marginal'];comparators=[x for x in d.method.unique() if x!='joint_tuned'];contrasts=[];rng=np.random.default_rng(7000001)
strata={cell:d[d.cell==cell] for cell in sorted(d.cell.unique())};strata['all']=d;strata['tight_feasible']=d[(d.kind.isin(['baseline_shift','mixture_shift']))&(d.quota==192)];strata['supported']=d[(d.kind=='control')|((d.kind.isin(['baseline_shift','mixture_shift']))&(d.quota==1536))]
for label,df in strata.items():
 for comp in comparators:
  x=df[df.method=='joint_tuned'].set_index('index');y=df[df.method==comp].set_index('index');assert x.index.equals(y.index);n=len(x);adjust=33 if comp in primary else 1;q=t.ppf(1-.05/(2*adjust),n-1)
  row=dict(stratum=label,comparator=comp,n=n,adjustment=adjust,gained=int((x.success&~y.success).sum()),lost=int((~x.success&y.success).sum()))
  for metric in ['additional','total']:
   a=x[metric].to_numpy();b=y[metric].to_numpy();diff=a-b;mean=float(diff.mean());se=float(diff.std(ddof=1)/np.sqrt(n));ratio=a.mean()/b.mean();rse=(a-ratio*b).std(ddof=1)/(np.sqrt(n)*b.mean())
   row.update({metric+'_difference':mean,metric+'_lo':mean-q*se,metric+'_hi':mean+q*se,metric+'_saving_fraction':1-ratio,metric+'_saving_lo':1-ratio-q*rse,metric+'_saving_hi':1-ratio+q*rse})
  if comp in primary and label in ['all','tight_feasible']:
   aa=x.additional.to_numpy();bb=y.additional.to_numpy();ii=rng.integers(0,n,(10000,n));bs=1-aa[ii].mean(-1)/bb[ii].mean(-1);row['bootstrap_saving_95']=np.quantile(bs,[.025,.975]).tolist()
  contrasts.append(row)
pd.DataFrame(contrasts).to_csv(out/'contrasts.csv',index=False)
preservation=[];success=[]
for cell in sorted(d.cell.unique()):
 sub=d[d.cell==cell];n=len(sub[sub.method=='variance']);ref=sub[sub.method=='variance'].set_index('index');tun=sub[sub.method=='tuned'].set_index('index')
 for method,control in [('joint_tuned',tun),('joint',ref),('joint_tuned',ref)]:
  z=sub[sub.method==method].set_index('index');loss=int((control.success&~z.success).sum());preservation.append(dict(cell=cell,method=method,control='tuned' if control is tun else 'variance',n=n,lost=loss,upper=float(beta.ppf(1-.05/8,loss+1,n-loss)) if loss<n else 1.))
 for method in ['joint_tuned','joint','tuned','guard64','guard256','priced_marginal']:
  z=sub[sub.method==method];s=int(z.success.sum());success.append(dict(cell=cell,method=method,n=n,success=s,lower=float(beta.ppf(.05/4,s,n-s+1)) if s else 0.))
main=[x for x in contrasts if x['stratum']=='tight_feasible' and x['comparator'] in primary]
preserve=[x for x in preservation if x['method']=='joint_tuned' and x['control']=='tuned'];supported=[x for x in success if x['method']=='joint_tuned' and (x['cell'].startswith('control') or x['cell'] in ['baseline_shift_1536','mixture_shift_1536'])]
criteria=dict(all_primary_tight_savings_at_least_15pct=all(x['additional_saving_fraction']>=.15 for x in main),all_primary_tight_adjusted_cost_intervals_below_zero=all(x['additional_hi']<0 for x in main),no_lost_tuned_replacements=all(x['lost']==0 for x in preserve),all_loss_upper_below_05=all(x['upper']<.05 for x in preserve),all_supported_success_lower_above_90=all(x['lower']>.90 for x in supported),overall_cost_intervals_below_zero=all(x['total_hi']<0 for x in contrasts if x['stratum']=='all' and x['comparator'] in primary))
result=dict(contracts=len(files),workflows=len(d),primary_comparators=primary,criteria=criteria,overall_pass=all(criteria.values()),preservation=preservation,success=success,contrasts=contrasts)
(out/'analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps(dict(contracts=len(files),workflows=len(d),criteria=criteria,overall_pass=all(criteria.values()),primary=main),indent=2))
