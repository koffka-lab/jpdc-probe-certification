"""Prespecified summaries; retain failures, energy limits and all comparators."""
from pathlib import Path
import gzip,json,hashlib
import numpy as np,pandas as pd
from scipy.stats import t
from experiment import TARIFF,CPU_TARIFF,v,serial
P=Path(__file__).resolve().parent
def interval(x,m=8):
 x=np.asarray(x,float);mu=x.mean();half=t.ppf(1-.05/(2*m),len(x)-1)*x.std(ddof=1)/np.sqrt(len(x));return float(mu),float(mu-half),float(mu+half)
def main():
 files=sorted((P/'records').glob('*.json.gz'));assert len(files)==60
 freeze=json.loads((P/'FREEZE.json').read_text())
 for f,h in freeze['sha256'].items():assert hashlib.sha256((P/f).read_bytes()).hexdigest()==h
 snaps=[];missions=[];events=[];audits=observations=0;invalid_true_risk=0;maxledger=0.
 for f in files:
  b=json.loads(gzip.decompress(f.read_bytes()));e=b['environment'];assert not b['pilot']
  check=list(b['snapshots'])
  for r in b['missions']:
   check+=r['audits'];maxledger=max(maxledger,r['energy_ledger_error'])
   assert r['attempted']==sum(r['routes'])==r['delivered']+r['failures']
   assert r['attempted']+r['unserved']==16000 and r['stale_uses']==0
   assert np.all(np.array(r['final'])>=-1e-8)
   assert abs(np.sum(np.array(r['initial'])-r['final'])-sum(r['energy'].values()))<1e-6
   row={k:val for k,val in r.items() if k not in ['audits','events','initial','final','energy','routes']}
   row.update(block=b['block'],**{k+'_energy':val for k,val in r['energy'].items()},low_packets=r['routes'][0],medium_packets=r['routes'][1],high_packets=r['routes'][2],service_energy=sum(val for k,val in r['energy'].items() if k!='background')+r['controller_energy'],total_energy=sum(r['energy'].values())+r['controller_energy'])
   missions.append(row)
   events.extend(dict(block=b['block'],method=r['method'],quota=r['quota'],**x) for x in r['events'])
  for r in check:
   n=np.zeros((2,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((2,3)),np.ones((2,3)),np.array(0.),np.zeros(2,int),np.zeros(2,int))
   amounts={'baseline':0.,'audit':0.};cache={}
   for x in r['records']:
    c,i,start,count=x['context'],x['action'],x['start'],x['n'];key=(c,i,x['kind'])
    if key not in cache:
     rng=np.random.default_rng([71713,e['seed'],r['epoch'],c,i,0 if x['kind']=='baseline' else 1]);u=rng.random(40000)
     q=e['b'][c] if i==0 else e['q'][r['candidate']][c]
     cache[key]=(u<e['p'][c],u<q)
    jj,kk=cache[key];assert int(jj[start:start+count].sum())==x['j'] and int(kk[start:start+count].sum())==x['k']
    assert x['cost']==count+x['j']*(TARIFF[x['path']]-1)
    assert x['path']==(2 if i==0 else r['candidate']);amounts[x['kind']]+=x['cost'];observations+=count
    s.n[c,i]+=count;s.j[c,i]+=x['j'];s.k[c,i]+=x['k']
   assert np.array_equal(s.n,r['counts']) and np.array_equal(s.k,r['failures'])
   # Endpoint replay uses acquisition batch boundaries. Final raw endpoint is
   # only a weaker diagnostic than the recorded intersected endpoint.
   assert abs(amounts['baseline']-r['baseline_energy'])<1e-8
   assert abs(amounts['audit']-r['optional_energy'])<1e-8 and amounts['audit']<=2*r['quota']+1e-8
   if r['success']:
    assert r['risk_upper']<=.15+1e-10 and r['admitted']
    true=max(.7*np.array(e['b'])+.3*np.array(e['q'][r['candidate']]))
    invalid_true_risk+=int(true>.15)
   audits+=1
  for r in b['snapshots']:
   row={k:val for k,val in r.items() if k not in ['records','checks','counts','failures']};row['additional_energy']=r['optional_energy']+r['controller_energy'];snaps.append(row)
 S=pd.DataFrame(snaps);M=pd.DataFrame(missions);assert len(S)==600 and len(M)==240
 S.to_csv(P/'snapshots.csv',index=False);M.to_csv(P/'missions.csv',index=False)
 pd.DataFrame(events).to_csv(P/'events.csv',index=False)
 summaries=S.groupby(['law','quota','method']).agg(n=('block','size'),replacements=('success','sum'),admitted=('admitted','sum'),additional_energy=('additional_energy','mean'),renewed_acquisition=('total_acquisition','mean'),controller_seconds=('controller_seconds','mean')).reset_index();summaries.to_csv(P/'snapshot_summary.csv',index=False)
 ms=M.groupby(['law','quota','method']).agg(n=('block','size'),delivered=('delivered','mean'),attempted=('attempted','mean'),replacements=('replacements','mean'),audit_energy=('audit_energy','mean'),baseline_energy=('baseline_energy','mean'),service_energy=('service_energy','mean'),total_energy=('total_energy','mean'),low_packets=('low_packets','mean'),medium_packets=('medium_packets','mean'),high_packets=('high_packets','mean')).reset_index();ms.to_csv(P/'mission_summary.csv',index=False)
 contrasts=[]
 for law in ['benign','near_binding']:
  for quota in [192,6144]:
   j=S[(S.law==law)&(S.quota==quota)&(S.method=='joint')].set_index('block')
   for method in ['guard256','priced_marginal']:
    c=S[(S.law==law)&(S.quota==quota)&(S.method==method)].set_index('block')
    for metric in ['additional_energy','total_acquisition']:
     mu,lo,hi=interval(j[metric]-c[metric]);contrasts.append(dict(law=law,quota=quota,control=method,metric=metric,difference=mu,lo=lo,hi=hi,saving_pct=100*(1-j[metric].mean()/c[metric].mean()),lost=int((c.success&~j.success).sum()),gained=int((j.success&~c.success).sum())))
 C=pd.DataFrame(contrasts);C.to_csv(P/'contrasts.csv',index=False)
 mc=[]
 for law in ['benign','near_binding']:
  for quota in [192,6144]:
   j=M[(M.law==law)&(M.quota==quota)&(M.method=='joint')].set_index('block')
   for method in ['guard256','priced_marginal','skip_small','immediate']:
    c=M[(M.law==law)&(M.quota==quota)&(M.method==method)].set_index('block')
    for metric in ['delivered','attempted','audit_energy','baseline_energy','service_energy','total_energy']:
     mu,lo,hi=interval(j[metric]-c[metric],m=16);mc.append(dict(law=law,quota=quota,control=method,metric=metric,difference=mu,lo=lo,hi=hi))
 pd.DataFrame(mc).to_csv(P/'mission_contrasts.csv',index=False)
 report=dict(status='PASS',snapshot_workflows=600,mission_workflows=240,contracts=60,mission_contracts=24,reconstructed_acquisitions=audits,regenerated_observations=observations,max_energy_ledger_error=maxledger,unsafe_true_risk_replacements=invalid_true_risk,model='Simulation in illustrative normalized energy units; no battery-power measurements',error_allocation='Eight adaptive epochs: risk .04/8 and continuation cost .005/8 each',criteria='No universal superiority criterion. Report all paired effects, renewal and service outcomes.')
 (P/'validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));print(summaries.to_string(index=False));print(C.to_string(index=False))
if __name__=='__main__':main()
