"""Frozen paired analysis and reconstruction for the security application."""
from pathlib import Path
import gzip,hashlib,json
import numpy as np,pandas as pd
from scipy.stats import t
from network import episodes,TARIFF,LANES,true_risk,phase_environment
P=Path(__file__).resolve().parent
def interval(x,m):
 x=np.array(x,float);mu=x.mean();h=t.ppf(1-.05/(2*m),len(x)-1)*x.std(ddof=1)/np.sqrt(len(x));return float(mu),float(mu-h),float(mu+h)
def main():
 for n,h in json.loads((P/'FREEZE.json').read_text())['sha256'].items():assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
 files=sorted((P/'records').glob('*.json.gz'));assert len(files)==48
 snaps=[];missions=[];events=[];reconstructed=observations=unsafe=0;maxcost=0.
 for f in files:
  b=json.loads(gzip.decompress(f.read_bytes()));e=b['environment'];assert not b['pilot'] and e['seed']==2931000+b['block']
  checks=[(e,r) for r in b['snapshots']]
  for m in b['missions']:
   checks.extend((phase_environment(e,r['phase']),r) for r in m['audits'])
   assert m['delivered']+m['failed']+m['unserved']==8000
   assert sum(m['routes'])==m['delivered']+m['failed']==sum(m['reasons'].values()) and m['stale_uses']==0
   assert m['max_queue']<=16
   assert abs(m['total_cost']-m['deployment_cost']-m['baseline_cost']-m['optional_cost']-m['controller_seconds'])<1e-7
   row={k:v for k,v in m.items() if k not in ['audits','events','epochs','routes','reasons']}
   row.update(block=b['block'],low_packets=m['routes'][0],medium_packets=m['routes'][1],high_packets=m['routes'][2],**m['reasons'])
   # 'delivered' in reasons is continuation-only; retain total delivery explicitly.
   row['delivered']=m['delivered'];row['continuation_delivered']=m['reasons']['delivered']
   missions.append(row);events.extend(dict(block=b['block'],method=m['method'],quota=m['quota'],**x) for x in m['events'])
  for pe,r in checks:
   cache={};n=np.zeros((2,2),int);k=n.copy();cost={'baseline':0.,'audit':0.};forwarding=0
   for x in r['records']:
    c,path,kind=x['context'],x['path'],x['kind'];key=(c,path,kind)
    if key not in cache:cache[key]=episodes(pe,r['epoch'],c,path,kind)
    z=cache[key];start,count=x['start'],x['n'];jj,kk,dd,cc=[int(y[start:start+count].sum()) for y in z]
    assert (jj,kk,dd,cc)==(x['j'],x['k'],x['unreachable'],x['congestion']) and kk==dd+cc
    assert x['cost']==count+jj*(TARIFF[path]-1);cost[kind]+=x['cost'];forwarding+=count+jj*3*LANES[path]
    assert path==(2 if x['action']==0 else r['candidate'])
    n[c,x['action']]+=count;k[c,x['action']]+=kk;observations+=count
   assert np.array_equal(n,r['counts']) and np.array_equal(k,r['failures'])
   err=max(abs(cost['baseline']-r['baseline_cost']),abs(cost['audit']-r['optional_cost']));maxcost=max(maxcost,err)
   assert err<1e-8 and r['optional_cost']<=2*r['quota']+1e-8
   if r['success']:
    assert r['admitted'] and r['risk_upper']<=.15+1e-9
    unsafe+=int(np.max(.7*true_risk(pe,2)+.3*true_risk(pe,r['candidate']))>.15)
   reconstructed+=1
  for r in b['snapshots']:
   row={k:v for k,v in r.items() if k not in ['records','checks','counts','failures']};row['additional_cost']=r['optional_cost']+r['controller_cost']
   row['audit_unreachable']=sum(x['unreachable'] for x in r['records'] if x['kind']=='audit');row['audit_congestion']=sum(x['congestion'] for x in r['records'] if x['kind']=='audit')
   snaps.append(row)
 S=pd.DataFrame(snaps);M=pd.DataFrame(missions);assert len(S)==480 and len(M)==240
 S.to_csv(P/'snapshots.csv',index=False);M.to_csv(P/'missions.csv',index=False);pd.DataFrame(events).to_csv(P/'events.csv',index=False)
 ss=S.groupby(['law','quota','method']).agg(n=('block','size'),replacements=('success','sum'),baseline_admitted=('admitted','sum'),additional_cost=('additional_cost','mean'),renewed_cost=('total_acquisition','mean'),controller_seconds=('controller_seconds','mean'),audit_unreachable=('audit_unreachable','mean'),audit_congestion=('audit_congestion','mean')).reset_index();ss.to_csv(P/'snapshot_summary.csv',index=False)
 ms=M.groupby(['quota','method']).agg(n=('block','size'),delivered=('delivered','mean'),failed=('failed','mean'),unserved=('unserved','mean'),optional_cost=('optional_cost','mean'),baseline_cost=('baseline_cost','mean'),total_cost=('total_cost','mean'),replacements=('replacements','mean'),low_packets=('low_packets','mean'),medium_packets=('medium_packets','mean'),high_packets=('high_packets','mean'),unreachable=('unreachable','mean'),overflow=('overflow','mean'),deadline=('deadline','mean'),max_failure_run=('max_failure_run','mean'),mean_total_queue=('mean_total_queue','mean')).reset_index();ms.to_csv(P/'mission_summary.csv',index=False)
 contrasts=[]
 for law in ['benign','congested','unreachable']:
  for quota in [192,6144]:
   j=S[(S.law==law)&(S.quota==quota)&(S.method=='joint')].set_index('block')
   for method in ['guard256','priced_marginal']:
    c=S[(S.law==law)&(S.quota==quota)&(S.method==method)].set_index('block')
    for metric in ['additional_cost','total_acquisition']:
     mu,lo,hi=interval(j[metric]-c[metric],12)
     contrasts.append(dict(law=law,quota=quota,control=method,metric=metric,difference=mu,lo=lo,hi=hi,saving_pct=100*(1-j[metric].mean()/c[metric].mean()),lost=int((c.success&~j.success).sum()),gained=int((j.success&~c.success).sum())))
 C=pd.DataFrame(contrasts);C.to_csv(P/'contrasts.csv',index=False)
 mc=[]
 for quota in [192,6144]:
  j=M[(M.quota==quota)&(M.method=='joint')].set_index('block')
  for method in ['guard256','priced_marginal','skip_small','immediate']:
   c=M[(M.quota==quota)&(M.method==method)].set_index('block')
   for metric in ['delivered','failed','optional_cost','baseline_cost','total_cost','max_failure_run','forwarding_copies']:
    mu,lo,hi=interval(j[metric]-c[metric],8);mc.append(dict(quota=quota,control=method,metric=metric,difference=mu,lo=lo,hi=hi))
 pd.DataFrame(mc).to_csv(P/'mission_contrasts.csv',index=False)
 val=dict(status='PASS',contracts=48,mission_contracts=24,snapshots=480,missions=240,reconstructed_acquisitions=reconstructed,regenerated_observations=observations,max_cost_ledger_error=maxcost,true_reset_risk_violating_replacements=unsafe,scope='Independent reset-episode risk only; persistent queue/attack mission transfer is unproved')
 (P/'validation.json').write_text(json.dumps(val,indent=2));print(json.dumps(val,indent=2));print(ss.to_string(index=False));print(ms.to_string(index=False))
if __name__=='__main__':main()
