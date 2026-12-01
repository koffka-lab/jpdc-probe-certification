"""Prespecified block-paired analysis; no exclusion of unsuccessful investigations."""
from pathlib import Path
import json,gzip,argparse,random
import numpy as np
import pandas as pd
from scipy.stats import t,beta
P=Path(__file__).resolve().parent
def metrics(block,e,r):
 service=r.get('service',{});sr=service.get('rows',[]);epochs=r.get('epochs',[])
 audit=[call for ep in epochs for call in ep.get('calls',[])]
 ar=[row for call in audit for row in call.get('rows',[])]
 requested=int(np.ceil(e['duration']/e['arrival_interval']))
 requested_bytes=0
 for idx in range(requested):
  c=idx%e['C'];u=random.Random(f"service:{e['seed']}:{idx}").random()
  count=e['sizes'][0] if u<e['mix'][c][0] else e['sizes'][1] if u<sum(e['mix'][c][:2]) else e['sizes'][2]
  requested_bytes+=4096*count
 good=sum(x.get('k',1)==0 for x in sr);delivered=sum(x.get('delivered_bytes',0) for x in sr)
 timely=sum(x.get('delivered_bytes',0) for x in sr if x.get('k',1)==0)
 longest=streak=0
 for x in sorted(sr,key=lambda x:x['index']):
  streak=streak+1 if x.get('k',1) else 0;longest=max(longest,streak)
 q=service.get('samples',[]);backlogs=[sum(y.get('backlog',0) for y in x['qdisc']) for x in q]
 before=service.get('before',{});after=service.get('after',{})
 pathbytes={p:sum(after[p][k]-before[p][k] for k in ['tx_bytes','rx_bytes']) for p in before if p in after}
 return dict(block=block,load=e['load'],quota=r['quota'],method=r['method'],complete=r.get('complete',False),epochs=len(epochs),admitted=sum(x.get('admitted',False) for x in epochs),replacements=sum(x.get('success',False) for x in epochs),both_replace=all(x.get('success',False) for x in epochs) and len(epochs)==2,renewal_wall=sum(x.get('baseline_wall',x.get('qualification_wall',0)) for x in epochs),qualification_wall=r.get('startup_wall',0)+sum(x.get('qualification_wall',0) for x in epochs),controller_wall=sum(x.get('controller_accounted_wall',x.get('cpu',0)) for x in epochs),job_wall=r['complete_job_wall'],nominal_acquisition=sum(x.get('nominal_total',0) for x in epochs),audit_observations=len(ar),audit_deadline_failures=sum(x['k'] for x in ar),audit_payload_bytes=sum(x.get('payload_bytes',0) for x in audit),service_requested=requested,requested_bytes=requested_bytes,timely_byte_fraction=timely/max(1,requested_bytes),service_recorded=len(sr),service_deadline_failures=requested-good,service_failure_rate=(requested-good)/requested,delivered_bytes=delivered,timely_bytes=timely,longest_failure_run=longest,queue_delay_p95=float(np.quantile([x['queue_delay'] for x in sr],.95)) if sr else None,queue_nonempty_fraction=float(np.mean(np.array(backlogs)>0)) if backlogs else None,max_backlog=max(backlogs,default=0),max_application_queue=max((sum(x['application_queues']) for x in q),default=0),total_interface_bytes=sum(pathbytes.values()),secondary_interface_bytes=sum(v for k,v in pathbytes.items() if k!='p1'),minimum_path_share=min(pathbytes.values(),default=0)/max(1,sum(pathbytes.values())),service_errors=len(service.get('errors',[])))
def interval(values,alpha):
 v=np.asarray(values,float);mean=float(v.mean());half=float(t.ppf(1-alpha/2,len(v)-1)*v.std(ddof=1)/np.sqrt(len(v))) if len(v)>1 else float('nan')
 return mean,mean-half,mean+half
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--pilot',action='store_true');ap.add_argument('--partial',action='store_true');args=ap.parse_args()
 source=P/('pilots' if args.pilot else 'records');out=P/('pilot_analysis' if args.pilot else 'analysis');out.mkdir(exist_ok=True)
 records=[json.loads(gzip.decompress(p.read_bytes())) for p in sorted(source.glob('*.json.gz'))]
 if not args.pilot and not args.partial:assert len(records)==12,'Twelve complete blocks required; use --partial for progress only'
 rows=[metrics(rec['block'],rec['e'],r) for rec in records for r in rec['runs']]
 df=pd.DataFrame(rows);df.to_csv(out/'outcomes.csv',index=False)
 endpoints=['qualification_wall','nominal_acquisition','replacements','timely_bytes','timely_byte_fraction','delivered_bytes','service_failure_rate','longest_failure_run','queue_delay_p95','job_wall','secondary_interface_bytes','controller_wall']
 contrasts=[]
 # 12 comparisons per endpoint: two controls, two allowances, three declared strata.
 for load in ['all','light','busy']:
  sub=df if load=='all' else df[df.load==load]
  for quota in [96,6144]:
   for control in ['guard256','priced_marginal_pure']:
    j=sub[(sub.quota==quota)&(sub.method=='joint')].set_index('block')
    c=sub[(sub.quota==quota)&(sub.method==control)].set_index('block')
    common=j.index.intersection(c.index)
    if not len(common):continue
    for endpoint in endpoints:
     a=j.loc[common,endpoint].astype(float);b=c.loc[common,endpoint].astype(float)
     mean,lo,hi=interval(a-b,.05/12)
     contrasts.append(dict(stratum=load,quota=quota,control=control,endpoint=endpoint,n=len(common),joint_mean=a.mean(),control_mean=b.mean(),difference=mean,lower=lo,upper=hi,relative_reduction=1-a.mean()/b.mean() if b.mean() else None))
 pd.DataFrame(contrasts).to_csv(out/'contrasts.csv',index=False)
 immediate=[]
 for quota in [96,6144]:
  for method in ['joint','guard256','priced_marginal_pure']:
   a=df[(df.quota==quota)&(df.method==method)].set_index('block');b=df[df.method=='immediate'].set_index('block');common=a.index.intersection(b.index)
   if not len(common):continue
   for endpoint in ['qualification_wall','timely_bytes','service_failure_rate','job_wall','secondary_interface_bytes']:
    mean,lo,hi=interval(a.loc[common,endpoint]-b.loc[common,endpoint],.05/6)
    immediate.append(dict(quota=quota,method=method,endpoint=endpoint,n=len(common),difference=mean,lower=lo,upper=hi))
 pd.DataFrame(immediate).to_csv(out/'immediate.csv',index=False)
 df.groupby(['load','quota','method']).mean(numeric_only=True).to_csv(out/'summary.csv')
 disc=[]
 for quota in [96,6144]:
  for control in ['guard256','priced_marginal_pure']:
   misses=gains=0
   for rec in records:
    jj=[r for r in rec['runs'] if r['method']=='joint' and r['quota']==quota];cc=[r for r in rec['runs'] if r['method']==control and r['quota']==quota]
    if not jj or not cc:continue
    for j,c in zip(jj[0]['epochs'],cc[0]['epochs']):
     misses+=bool(c.get('success') and not j.get('success'));gains+=bool(j.get('success') and not c.get('success'))
   disc.append(dict(quota=quota,control=control,control_only=misses,joint_only=gains))
 def contrast(q,c,k):return next((x for x in contrasts if x['stratum']=='all' and x['quota']==q and x['control']==c and x['endpoint']==k),None)
 controls=['guard256','priced_marginal_pure'];criteria={}
 if not args.pilot and not args.partial:
  criteria['renewal_inclusive_cost']=all(contrast(96,c,'qualification_wall')['relative_reduction']>=.05 and contrast(96,c,'qualification_wall')['upper']<0 for c in controls)
  criteria['no_control_only_replacement']=all(x['control_only']==0 for x in disc)
  criteria['at_least_one_joint_replacement']=bool(df[df.method=='joint'].replacements.sum()>0)
  criteria['service_noninferiority']=all(contrast(q,c,'service_failure_rate')['upper']<.01 and contrast(q,c,'timely_byte_fraction')['lower']>-.05 for q in [96,6144] for c in controls)
  criteria['complete_execution']=bool(df.complete.all() and len(rows)==84)
 result=dict(blocks=len(records),workflows=len(rows),execution_failures=int((~df.complete).sum()),discordances=disc,criteria=criteria,all_criteria_pass=all(criteria.values()) if criteria else None,partial=args.partial,pilot=args.pilot)
 (out/'analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
