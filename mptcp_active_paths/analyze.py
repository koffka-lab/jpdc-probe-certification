from pathlib import Path
import json,gzip,hashlib,random,argparse,sys
import numpy as np,pandas as pd
from scipy.stats import t,beta
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'optimized_completion'))
from bounds_core import v
from pooled_fast import pooled_bound
def total(counter):return sum(x['tx_bytes']+x['rx_bytes'] for x in counter.values())
def delta(a,b):
 for p in a:
  for k in a[p]:assert b[p][k]>=a[p][k],(p,k)
 return total(b)-total(a)
def rpc(items):return sum(x.get('_rpc_request_bytes',0)+x.get('_rpc_response_bytes',0) for x in items)
def ci(x,m=4):
 x=np.asarray(x,float);mean=float(x.mean());h=float(t.ppf(1-.05/(2*m),len(x)-1)*x.std(ddof=1)/np.sqrt(len(x)))
 return mean,mean-h,mean+h
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--partial',action='store_true');a=ap.parse_args()
 for n,h in json.loads((P/'FREEZE.json').read_text())['sha256'].items():assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h,n
 files=sorted((P/'records').glob('[0-9][0-9][0-9].json.gz'))
 if not a.partial:assert len(files)==40,len(files)
 rows=[];deploy=[];sizes=[];calls=episodes=states=stops=cancel=0;stale=0;errors=[];paths_data=[]
 for f in files:
  b=json.loads(gzip.decompress(f.read_bytes()));assert len(b['epochs'])==1
  for ep in b['epochs']:
   e=ep['e'];paths=e['paths'];stale+=ep['stale_rejected'];base=ep.get('baseline');hist=(base or ep.get('baseline_error',{})).get('host_total',0)+ep['setup']['host_total']
   if base:
    histbytes=delta(base['begin']['before'],base['end']['counters']);baseobs=[x for x in base['calls'] if x['stream']==0];assert len(baseobs)==2
   else:
    histbytes=np.nan;errors.append(dict(block=b['block'],paths=paths,type='baseline',error=ep.get('baseline_error')))
   runs=ep['runs'] if base else [dict(method=m,quota=q,success=False,admitted=False,reason='baseline_failure',complete_job_wall=0.) for q,m in [(q,m) for q in [96,6144] for m in ['guard256','priced_marginal_pure','joint']]+[(0,'immediate')]]
   allcalls=list(base['calls']) if base else []
   for r in runs:
    if r.get('error'):errors.append(dict(block=b['block'],paths=paths,method=r['method'],quota=r['quota'],error=r['error']))
    ca=r.get('calls',[]);warm=r.get('warmup',[]);de=r.get('deployment',[]);allcalls+=warm+ca+de
    valid='acquisition_snapshot' in r and 'end' in r
    aw=r.get('acquisition_wall',r['complete_job_wall']);jw=r['complete_job_wall']
    abytes=delta(r['begin']['before'],r['acquisition_snapshot']['counters']) if valid else np.nan
    jbytes=delta(r['begin']['before'],r['end']['counters']) if valid else np.nan
    secondary_acq=sum(v['tx_bytes']+v['rx_bytes']-r['begin']['before'][k]['tx_bytes']-r['begin']['before'][k]['rx_bytes'] for k,v in r['acquisition_snapshot']['counters'].items() if k!='p1') if valid else np.nan
    secondary_job=sum(v['tx_bytes']+v['rx_bytes']-r['begin']['before'][k]['tx_bytes']-r['begin']['before'][k]['rx_bytes'] for k,v in r['end']['counters'].items() if k!='p1') if valid else np.nan
    mgmt=rpc(([r['begin']] if 'begin' in r else [])+warm+ca+de+([r['acquisition_snapshot']] if valid else [])+([r['end']] if 'end' in r else []))
    good=sum(x['n']-x['k'] for x in de);nr=sum(x['n'] for x in de)
    sent_payload=sum(x['payload_bytes'] for x in de)
    timely_payload=4096*sum(z['chunks'] for x in de for z in x['rows'] if not z['k'])
    cancelled_payload=4096*sum(z['sent'] for x in de for z in x['rows'] if z['cancelled'])
    committed=sum(not z['cancelled'] for x in de for z in x['rows'])
    deployment_episode_bytes=sum(delta(x['before'],x['after']) for x in de)
    deployment_bytes=jbytes-abytes if valid else np.nan
    rows.append(dict(block=b['block'],execution_session=1,paths=paths,quota=r['quota'],method=r['method'],admitted=r['admitted'],replacement=r['success'],reason=r.get('reason'),
      acquisition_wall=aw,complete_job_wall=jw,renewal_acquisition_wall=hist+aw,renewal_job_wall=hist+jw,historical_wall=hist,
      acquisition_bytes=abytes,job_bytes=jbytes,secondary_acquisition_bytes=secondary_acq,secondary_job_bytes=secondary_job,renewal_acquisition_bytes=histbytes+abytes,renewal_job_bytes=histbytes+jbytes,
      management_payload_bytes=mgmt,nominal_optional=r.get('optional',np.nan),controller_wall=r.get('cpu',0.),
      delivered_records=good,deployment_records=nr,goodput=good/jw if jw>0 else 0.,deployment_wall=sum(x['wall'] for x in de),
      deployment_payload=sent_payload,deployment_bytes=deployment_bytes,deployment_episode_bytes=deployment_episode_bytes,deployment_failures=sum(x['k'] for x in de),
      timely_payload=timely_payload,cancelled_payload=cancelled_payload,committed_records=committed,
      bytes_per_timely_record=deployment_bytes/good if good else np.nan,
      timely_payload_goodput=timely_payload/jw if jw>0 else 0.))
    if 'records' in r:
     n=np.zeros((2,2),int);s=v.State(n.copy(),n.copy(),n.copy(),np.zeros((2,3)),np.ones((2,3)),np.array(0.),np.zeros(2,int),np.zeros(2,int));paidbase=None
     observed=iter(ca)
     for k,(dn,dj,dk) in enumerate(r['records']):
      dn,dj,dk=map(lambda x:np.array(x,int),(dn,dj,dk));assert np.all((dk<=dj)&(dj<=dn))
      if k==0:
       assert dn.tolist()==[[e['prior'][0],0],[e['prior'][1],0]]
       for c in range(2):assert dj[c,0]==baseobs[c]['j'] and dk[c,0]==baseobs[c]['k']
      else:
       for c,i in np.argwhere(dn>0):
        actual=next(observed)
        assert (actual['c'],actual['i'],actual['start'],actual['n'],actual['j'],actual['k'])==(c,i,s.n[c,i],dn[c,i],dj[c,i],dk[c,i])
      v.update(s,dn,dj,dk,np.array(e['costs']));states+=1
      if k==0:paidbase=float(s.paid)
     assert next(observed,None) is None
     optional=sum(x['n']+x['j']*(e['costs'][x['c']][x['i']]-1) for x in ca)
     assert abs(optional-r['optional'])<1e-8 and abs(float(s.paid)-paidbase-r['optional'])<1e-8
     assert abs(float(v.target_bounds(s,e['target']).max())-r['risk_upper'])<1e-8
     assert r['optional']<=2*r['quota']+1e-8
     if r['success']:assert r['risk_upper']<=.15+1e-10 and e['L']*r['gain_lower']>=r['optional']+r['cpu']/e['unit']-.01
     if r['reason']=='structural_stop':
      val=pooled_bound(s,e['target'],np.array(e['costs']),2*r['quota']-r['optional'],simple=r['method']=='priced_marginal_pure',segments=64)[0]
      assert abs(val-r['checks'][-1]['need'])<1e-6, (val,r['checks'][-1]['need']);stops+=1
    for c in de:
     deploy.append(dict(block=b['block'],paths=paths,quota=r['quota'],method=r['method'],replacement=r['success'],context=c['c'],n=c['n'],failures=c['k'],wall=c['wall'],payload=c['payload_bytes']))
     for size in [1,4,16]:
      rr=[x for x in c['rows'] if x['chunks']==size]
      sizes.append(dict(block=b['block'],paths=paths,quota=r['quota'],method=r['method'],replacement=r['success'],context=c['c'],size=size,n=len(rr),failures=sum(x['k'] for x in rr)))
    if valid:
     for name,end in r['end']['counters'].items():
      old=r['begin']['before'][name];paths_data.append(dict(block=b['block'],paths=paths,quota=r['quota'],method=r['method'],path=name,tx_bytes=end['tx_bytes']-old['tx_bytes'],rx_bytes=end['rx_bytes']-old['rx_bytes']))
   for call in allcalls:
    calls+=1;rr=call['rows'];assert len(rr)==call['n'] and sum(x['j'] for x in rr)==call['j'] and sum(x['k'] for x in rr)==call['k']
    assert call['payload_bytes']==4096*sum(x['sent'] for x in rr)
    assert call['framing_cancel_bytes']==4*sum(x['sent'] for x in rr)+20*sum(x['cancelled'] for x in rr)
    assert delta(call['before'],call['after'])>=call['payload_bytes']+call['framing_cancel_bytes']
    for x in call['states']:
     assert x['subflows']==paths and not x['fallback']
     assert {(a['local'],a['remote']) for a in x['addresses']}=={(f'10.77.{p}.1',f'10.77.{p}.2') for p in range(1,paths+1)}
    for z in rr:
     key=0 if call['stream']==200 else call['i'];u=random.Random(f"{e['seed']}:{call['c']}:{call['stream']}:{key}:{z['index']}").random()
     mix=e['mix'][call['c']];expected=e['sizes'][0] if u<mix[0] else e['sizes'][1] if u<sum(mix[:2]) else e['sizes'][2]
     assert expected==z['chunks'];assert z['payload_acks']==z['sent'] and 0<z['sent']<=z['chunks']
     assert z['j']==int(z['cancelled'] or z['ack_elapsed']>e['unit'])
     assert z['k']==int(z['cancelled'] or z['ack_elapsed']>z['deadline'])
     assert z['deadline']==e['unit']*e['costs'][call['c']][z['action']]
     assert z['cancelled']==(z['sent']<z['chunks']);episodes+=1;cancel+=z['cancelled']
 d=pd.DataFrame(rows);de=pd.DataFrame(deploy);sz=pd.DataFrame(sizes)
 if a.partial:
  print(json.dumps(dict(blocks=len(files),workflows=len(d),calls=calls,episodes=episodes,confidence_states=states,structural_stops=stops,errors=len(errors)),indent=2));return
 assert len(d)==280
 d.to_csv(P/'outcomes.csv',index=False);de.to_csv(P/'deployment_contexts.csv',index=False);sz.to_csv(P/'deployment_sizes.csv',index=False);pd.DataFrame(paths_data).to_csv(P/'path_bytes.csv',index=False)
 context_summary=[]
 for (paths,quota,method,context),g in de.groupby(['paths','quota','method','context']):
  rate=g.failures/g.n;m,lo,hi=ci(rate,m=14)
  context_summary.append(dict(paths=paths,quota=quota,method=method,context=context,blocks=len(g),n=int(g.n.sum()),failures=int(g.failures.sum()),mean_risk=m,lo=max(0,lo),hi=min(1,hi)))
 pd.DataFrame(context_summary).to_csv(P/'context_summary.csv',index=False)
 sz.groupby(['paths','quota','method','size'])[['n','failures']].sum().reset_index().to_csv(P/'size_summary.csv',index=False)
 metrics=['acquisition_wall','complete_job_wall','renewal_acquisition_wall','renewal_job_wall','acquisition_bytes','job_bytes','secondary_acquisition_bytes','secondary_job_bytes','renewal_acquisition_bytes','renewal_job_bytes','controller_wall','goodput','delivered_records','deployment_wall','deployment_payload','deployment_bytes','deployment_failures','timely_payload','cancelled_payload','committed_records','bytes_per_timely_record','timely_payload_goodput']
 summary=d.groupby(['paths','quota','method'])[metrics+['replacement','admitted']].mean().reset_index();summary.to_csv(P/'summary.csv',index=False)
 d.groupby(['execution_session','paths','quota','method'])[metrics+['replacement','admitted']].mean().reset_index().to_csv(P/'session_summaries.csv',index=False)
 contrasts=[]
 for paths in [4]:
  for quota in [96,6144]:
   a=d[(d.paths==paths)&(d.quota==quota)&(d.method=='joint')].set_index('block')
   for control in ['guard256','priced_marginal_pure']:
    b=d[(d.paths==paths)&(d.quota==quota)&(d.method==control)].set_index('block')
    for metric in metrics:
     x=a[metric]-b[metric];mean,lo,hi=ci(x)
     contrasts.append(dict(paths=paths,quota=quota,control=control,metric=metric,mean_difference=mean,lo=lo,hi=hi,saving_pct=float(100*(1-a[metric].mean()/b[metric].mean())) if b[metric].mean() else None))
    contrasts.append(dict(paths=paths,quota=quota,control=control,metric='replacement_discordance',lost=int((b.replacement&~a.replacement).sum()),gained=int((a.replacement&~b.replacement).sum())))
 c=pd.DataFrame(contrasts);c.to_csv(P/'contrasts.csv',index=False)
 success=[]
 for (paths,method),g in d[d.quota==6144].groupby(['paths','method']):
  count=int(g.replacement.sum());lower=float(beta.ppf(.05/3,count,len(g)-count+1)) if count else 0.
  success.append(dict(paths=int(paths),method=method,n=len(g),successes=count,simultaneous_lower=lower))
 def threshold(metric,pct):
  z=c[(c.quota==96)&(c.metric==metric)];return bool((z.saving_pct>=pct).all() and (z.hi<0).all())
 high=[z for z in contrasts if z.get('metric')=='replacement_discordance' and z['quota']==6144]
 preservation=all(z['simultaneous_lower']>.90 for z in success) and all(z['gained']>=z['lost'] for z in high)
 # Compare returned policies against independently executed immediate-reactive jobs.
 policy=[];immediate=[]
 for paths in [4]:
  ref=d[(d.paths==paths)&(d.method=='immediate')].set_index('block')
  for method in ['guard256','priced_marginal_pure','joint']:
   for quota in [96,6144]:
    x=d[(d.paths==paths)&(d.method==method)&(d.quota==quota)].set_index('block')
    m,lo,hi=ci(x.complete_job_wall-ref.complete_job_wall,m=6)
    immediate.append(dict(paths=paths,quota=quota,method=method,job_difference=m,lo=lo,hi=hi))
   x=d[(d.paths==paths)&(d.method==method)&(d.quota==6144)].set_index('block')
   m,lo,hi=ci(x.deployment_payload/128-ref.deployment_payload/128,m=3)
   wm,wl,wh=ci(x.deployment_bytes/128-ref.deployment_bytes/128,m=3)
   tm,tl,th=ci(x.deployment_wall/128-ref.deployment_wall/128,m=3)
   policy.append(dict(paths=paths,method=method,all_returned_target=bool(x.replacement.all()),payload_difference_per_record=m,lo=lo,hi=hi,payload_saving_pct=float(100*(1-x.deployment_payload.mean()/ref.deployment_payload.mean())),wire_difference_per_record=wm,wire_lo=wl,wire_hi=wh,wire_saving_pct=float(100*(1-x.deployment_bytes.mean()/ref.deployment_bytes.mean())),time_difference_per_record=tm,time_lo=tl,time_hi=th,failures=float(x.deployment_failures.mean()/128),reactive_failures=float(ref.deployment_failures.mean()/128)))
 criteria=dict(constrained_acquisition=threshold('acquisition_wall',10),constrained_complete_job=threshold('complete_job_wall',5),matched_replacement_requirement=preservation and all(z.get('lost',0)==0 for z in contrasts if z.get('metric')=='replacement_discordance'),secondary_acquisition_traffic=threshold('secondary_acquisition_bytes',15),target_transmission=all(x['hi']<0 and x['wire_hi']<0 for x in policy))
 pathshares=[];active_shares=[]
 px=pd.DataFrame(paths_data)
 for paths,g in px.groupby('paths'):
  totals=g.groupby('path').tx_bytes.sum();pathshares.append(dict(paths=int(paths),transmit_share={p:float(t/totals.sum()) for p,t in totals.items()}))
 for key,g in px.groupby(['paths','quota','method']):
  totals=g.groupby('path').tx_bytes.sum();active_shares.append(float((totals/totals.sum()).min()))
 criteria['active_paths']=min(active_shares)>=.05
 result=dict(integrity='PASS',blocks=40,contracts=40,workflows=len(d),acquisition_workflows=240,calls=calls,episodes=episodes,confidence_states=states,structural_stops=stops,cancellations=cancel,stale_records_rejected=stale,transport_errors=errors,criteria=criteria,all_criteria_pass=all(criteria.values()),success=success,policy=policy,immediate=immediate,path_shares=pathshares)
 (P/'analysis.json').write_text(json.dumps(result,indent=2));pd.DataFrame(policy).to_csv(P/'policy_comparison.csv',index=False);pd.DataFrame(immediate).to_csv(P/'immediate_comparison.csv',index=False)
 print(json.dumps({k:v for k,v in result.items() if k not in ['policy','immediate','transport_errors']},indent=2))
if __name__=='__main__':main()
