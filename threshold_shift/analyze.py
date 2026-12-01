from pathlib import Path
import json,gzip,hashlib
import numpy as np,pandas as pd
from scipy.stats import t,beta,binomtest
P=Path(__file__).resolve().parent
THRESHOLDS=['threshold','threshold_warm16','threshold_warm64']
def interval(x,alpha):
 x=np.asarray(x,float);h=t.ppf(1-alpha/2,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x));return float(x.mean()-h),float(x.mean()+h)
def main():
 freeze=json.loads((P/'FREEZE.json').read_text())
 for n,h in freeze['sha256'].items():assert hashlib.sha256((P.parent/n).read_bytes()).hexdigest()==h,n
 paths=sorted((P/'records').glob('*.json.gz'));assert len(paths)==960
 rows=[]
 for f in paths:
  d=json.loads(gzip.decompress(f.read_bytes()));e=d['contract'];ref=d['runs']['variance']
  for m,z in d['runs'].items():
   assert z['records']==ref['records'][:len(z['records'])],(e['seed'],m,'prefix')
   assert z['optional']<=e['budget']+1e-7
   if z['success']:assert z['risk_upper']<=.15+1e-10 and e['L']*z['gain_lower']>=z['additional']-1e-7
   rows.append(dict(index=d['index'],cell=e['cell'],kind=e['kind'],quota=e['quota'],C=e['C'],tariff=e['tariff'],prior=e['prior'][0],L=e['L'],method=m,admitted=z['admitted'],success=z['success'],reason=z['reason'],additional=z['additional'],optional=z['optional'],cpu=z['cpu'],screen_cpu=z['screen_cpu'],total=z['total'],baseline_total=z['baseline_total'],gain=z['gain'],batches=len(z['records'])-1))
 df=pd.DataFrame(rows);df.to_csv(P/'outcomes.csv',index=False)
 summary=[];contrasts=[];preservation=[]
 for (cell,m),g in df.groupby(['cell','method']):
  n=len(g);s=int(g.success.sum());summary.append(dict(cell=cell,method=m,n=n,admitted=int(g.admitted.sum()),success=s,success_lower=float(beta.ppf(.05/8,s,n-s+1)) if s else 0,additional=float(g.additional.mean()),total=float(g.total.mean()),net_saving=float((g.baseline_total-g.total).mean()),cpu=float(g.cpu.mean())))
 for cell,g in df.groupby('cell'):
  a=g[g.method=='structural'].set_index('index');v=g[g.method=='variance'].set_index('index');n=len(a);lost=int((v.success&~a.success).sum())
  preservation.append(dict(cell=cell,lost=lost,gained=int((a.success&~v.success).sum()),loss_upper=float(beta.ppf(1-.05/8,lost+1,n-lost)) if lost<n else 1))
  lower=next(z['success_lower'] for z in summary if z['cell']==cell and z['method']=='structural')
  for m in THRESHOLDS:
   b=g[g.method==m].set_index('index');gained=int((a.success&~b.success).sum());lost=int((b.success&~a.success).sum());discord=gained+lost;pval=float(binomtest(gained,discord,.5).pvalue) if discord else 1.
   x=a.total-b.total;lo,hi=interval(x,.05/24);extra=float((a.additional-b.additional).mean());recover=float(((a.success.astype(int)-b.success.astype(int))*a.L*a.gain).mean());ratio=max(0,extra)/recover if recover>0 else None
   rng=np.random.default_rng(31988);boot=x.to_numpy()[rng.integers(0,n,(10000,n))].mean(1)
   criteria=dict(success_requirement=lower>.90,replacement_gain=(gained-lost)/n>=.20 and pval<.05/24,net_cost=hi<0,extra_cost_fraction=ratio is not None and ratio<=.25)
   contrasts.append(dict(cell=cell,comparator=m,gained=gained,lost=lost,net_gain_pct=100*(gained-lost)/n,mcnemar_p=pval,additional_difference=extra,recovered_deployment_saving=recover,extra_fraction=ratio,total_difference=float(x.mean()),lower=lo,upper=hi,bootstrap_lower=float(np.quantile(boot,.025)),bootstrap_upper=float(np.quantile(boot,.975)),lifecycle_reduction_pct=float(-100*x.mean()/b.total.mean()),criteria=criteria,rescue_pass=all(criteria.values())))
 pd.DataFrame(summary).to_csv(P/'summary.csv',index=False);pd.DataFrame(contrasts).to_csv(P/'contrasts.csv',index=False)
 for factor in ['C','tariff','prior']:
  df.groupby(['cell',factor,'method']).agg(n=('success','size'),success=('success','sum'),additional=('additional','mean'),total=('total','mean')).reset_index().to_csv(P/f'by_{factor}.csv',index=False)
 report=dict(status='PASS',contracts=960,workflows=len(df),preservation=preservation,preservation_pass=all(z['lost']==0 and z['loss_upper']<.05 for z in preservation),summary=summary,contrasts=contrasts)
 (P/'analysis.json').write_text(json.dumps(report,indent=2));print(pd.DataFrame(summary).to_string(index=False));print(pd.DataFrame([{k:v for k,v in z.items() if k!='criteria'} for z in contrasts]).to_string(index=False));print('preservation',report['preservation_pass'])
if __name__=='__main__':main()
