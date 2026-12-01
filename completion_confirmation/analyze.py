from pathlib import Path
import json,gzip,hashlib
import numpy as np,pandas as pd
from scipy.stats import t,beta
P=Path(__file__).resolve().parent

def interval(x,alpha):
 x=np.asarray(x,float);n=len(x)
 if n<2:return [None,None]
 half=t.ppf(1-alpha/2,n-1)*x.std(ddof=1)/np.sqrt(n)
 return [float(x.mean()-half),float(x.mean()+half)]

def main():
 freeze=json.loads((P/'FREEZE.json').read_text())
 for name,sha in freeze['sha256'].items():assert hashlib.sha256((P.parent/name).read_bytes()).hexdigest()==sha,name
 paths=sorted((P/'records').glob('*.json.gz'));assert len(paths)==720
 rows=[];badprefix=[]
 for f in paths:
  d=json.loads(gzip.decompress(f.read_bytes()));e=d['contract'];ref=d['runs']['variance']
  for method,z in d['runs'].items():
   assert z['records']==ref['records'][:len(z['records'])],(e['seed'],method,'prefix')
   assert z['optional']<=e['budget']+1e-7
   if z['success']:assert z['risk_upper']<=.15+1e-10 and e['L']*z['gain_lower']>=z['additional']-1e-7
   rows.append(dict(index=d['index'],cell=e['cell'],C=e['C'],L=e['L'],method=method,admitted=z['admitted'],success=z['success'],reason=z['reason'],optional=z['optional'],online_cpu=z['cpu'],screen_cpu=z['screen_cpu'],additional=z['additional'],total=z['total'],base=z['base'],baseline_total=z['baseline_total'],gain=z['gain'],batches=len(z['records'])-1))
 df=pd.DataFrame(rows);df.to_csv(P/'outcomes.csv',index=False)
 summary=[]
 for (cell,method),g in df.groupby(['cell','method']):
  n=len(g);s=int(g.success.sum());summary.append(dict(cell=cell,method=method,n=n,admitted=int(g.admitted.sum()),success=s,success_lower=float(beta.ppf(.05/6,s,n-s+1)) if s else 0,additional=float(g.additional.mean()),total=float(g.total.mean()),waste=float(g.additional.where(~g.success,0).mean()),mean_screen_seconds=float(g.screen_cpu.mean())))
 pd.DataFrame(summary).to_csv(P/'summary.csv',index=False)
 contrasts=[];preserve=[]
 for cell,g in df.groupby('cell'):
  a=g[g.method=='structural'].set_index('index');v=g[g.method=='variance'].set_index('index');lost=int((v.success&~a.success).sum());gained=int((a.success&~v.success).sum());n=len(a)
  preserve.append(dict(cell=cell,n=n,lost=lost,gained=gained,lost_upper=float(beta.ppf(1-.05/6,lost+1,n-lost)) if lost<n else 1))
  for method in ['variance','cold_floor']:
   b=g[g.method==method].set_index('index');x=a.total-b.total;lo,hi=interval(x,.04/12);rng=np.random.default_rng(992);boots=x.values[rng.integers(0,len(x),(10000,len(x)))].mean(1)
   contrasts.append(dict(cell=cell,comparator=method,difference=float(x.mean()),lower=lo,upper=hi,bootstrap_lower=float(np.quantile(boots,.025)),bootstrap_upper=float(np.quantile(boots,.975)),acquisition_reduction_pct=float(100*(1-a.additional.mean()/b.additional.mean())),lifecycle_reduction_pct=float(-100*x.mean()/b.total.mean())))
 pd.DataFrame(contrasts).to_csv(P/'contrasts.csv',index=False)
 g=df[~df.cell.str.endswith('_384')];a=g[g.method=='structural'].set_index('index');v=g[g.method=='variance'].set_index('index');failed=~v.success
 x=a.additional[failed]-v.additional[failed];lo,hi=interval(x,.01)
 portfolio=dict(n_contracts=len(a),variance_failed=int(failed.sum()),screen_success=int(a.success.sum()),variance_success=int(v.success.sum()),failed_acquisition_reduction_pct=float(100*(1-a.additional[failed].mean()/v.additional[failed].mean())),failed_cost_difference=float(x.mean()),lower=lo,upper=hi,total_difference=float((a.total-v.total).mean()),lifecycle_reduction_pct=float(-100*(a.total-v.total).mean()/v.total.mean()))
 useful=next(x for x in summary if x['cell']=='comfortable_384' and x['method']=='structural')
 criteria=dict(preservation=all(x['lost']==0 and x['lost_upper']<.05 for x in preserve),useful_replacement=useful['success_lower']>.90,substantial_waste_reduction=portfolio['failed_acquisition_reduction_pct']>=20 and portfolio['upper']<0)
 report=dict(status='PASS',n_contracts=720,n_workflows=len(df),freeze_hashes='PASS',prefix_matches='PASS',criteria=criteria,preservation=preserve,portfolio=portfolio,summary=summary,contrasts=contrasts)
 (P/'analysis.json').write_text(json.dumps(report,indent=2));print(json.dumps(dict(criteria=criteria,portfolio=portfolio,preservation=preserve),indent=2));print(pd.DataFrame(summary).to_string(index=False))
if __name__=='__main__':main()
