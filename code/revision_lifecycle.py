"""Contract-bound renewal and deliberately unannounced transfer failures.
This is network-job simulation, not additional neural learning. An alarm is
retrospective evidence, never a guarantee against arbitrary future drift.
"""
from revision_core import *
from scipy.stats import beta
OUT=V/'lifecycle';OUT.mkdir(exist_ok=True)
JOBS=60;HORIZON=600;TTL=10;MAX_RENEWALS=60

def configuration(scenario,job):
 payload=1;scale=1.;drop=0.;shift=0.
 if scenario=='declared_payload_population':
  if job>=20:payload=4;scale=1.3
  if job>=40:drop=.08
 if scenario=='declared_outage' and job>=20:shift=.12
 if scenario=='hidden_outage' and job>=23:shift=.12
 key=(payload,scale,drop,shift if scenario!='hidden_outage' else 0.)
 return dict(payload=payload,scale=scale,drop=drop,shift=shift,key=key)

def draws(n,seed,c):
 w=worlds(n,seed,'shared_shocks',shift=c['shift']);w['initial']*=c['scale'];w['reserve']*=c['scale']
 if c['drop']:
  dead=np.random.default_rng(subseed(seed,918)).random(n)<c['drop'];w['initial'][dead,2,:]=np.inf;w['reserve'][dead,2]=np.inf
 w['early']=(w['initial']<=1).sum(2);w['h']=w['early']@np.array([9,3,1]);return w

def logging(n,seed,c,rho):
 w=draws(n,subseed(seed,911),c);a=draw_policy(rho,w['h'],np.random.default_rng(subseed(seed,912)));o=outcome(w,a);return dict(h=w['h'],action=a,failure=o['failure'],counts=o['counts'],deadline=o['deadline'],reserves=o['reserves'],messages=6+o['reserves']+np.isfinite(w['initial']).sum((1,2))+(np.isfinite(w['reserve'])&MASK[a]).sum(1))

def renew(seed,scenario,attempt,method,c):
 sd=np.random.SeedSequence([seed,['stable','declared_payload_population','declared_outage','hidden_outage'].index(scenario),attempt,5601]);delta=DELTA/MAX_RENEWALS;cost=dict(rounds=0,time=0.,invitations=0,messages=0,reserves=0)
 if method=='direct_lifetime':pols=[fixed_policies()['reactive']];rho=pols[0];nu=1.;p=None
 else:
  plan=logging(3000,subseed(sd,1),c,np.full((27,17),1/17));p,q,_,_=table(plan);pols=[policy_lp(p,q,e)[0] for e in EPS]+[fixed_policies()['reactive']];rho,nu=cheap_logger(pols);cost=costs(plan)
 log=logging(6000,subseed(sd,2),c,rho);cc=costs(log);cost={k:cost[k]+cc[k] for k in cc}
 cert=[certify_thinned(pol,log,rho,nu,delta/len(pols),subseed(sd,100+k)) for k,pol in enumerate(pols)];good=[k for k,x in enumerate(cert) if x['upper']<=RISK]
 if good:
  best=min(good,key=lambda k:float(np.sum(p[:,None]*pols[k]*COST))) if p is not None else 0;pol=pols[best];bound=cert[best]['upper']
 else:pol=None;bound=1.;best=None
 return pol,bound,cost,dict(seed=seed,scenario=scenario,attempt=attempt,method=method,configuration=c,admitted=bool(good),index=best,upper=bound,delta=delta,nu=nu,certificates=cert,cost=cost,policy=None if pol is None else pol.tolist())

def run():
 rows=[];events=[]
 for scenario in ['stable','declared_payload_population','declared_outage','hidden_outage']:
  for seed in range(5):
   for method in ['unsafe_reuse','cheap_lifetime','direct_lifetime']:
    pol=None;bound=1.;key=None;last=-TTL;attempt=0;history=[];alarm=False;ever=False
    for job in range(JOBS):
     c=configuration(scenario,job);knownchange=key is not None and tuple(c['key'])!=tuple(key);due=(not ever) or (method!='unsafe_reuse' and (knownchange or job-last>=TTL or alarm));co=dict(rounds=0,time=0.,invitations=0,messages=0,reserves=0);reason='reuse'
     if due:
      reason='initial' if not ever else 'known_change' if knownchange else 'alarm' if alarm else 'expiry';pol,bound,co,event=renew(seed,scenario,attempt,method,c);event.update(job=job,reason=reason);events.append(event);attempt+=1;last=job;key=c['key'];history=[];alarm=False;ever=True
     # All strategies get the same fresh latent outcome stream at each job.
     sd=np.random.SeedSequence([seed,['stable','declared_payload_population','declared_outage','hidden_outage'].index(scenario),job,5602]);w=draws(HORIZON,sd,c);deployed=pol is not None;fail=0;tm=0.;messages=0;reserved=0
     if deployed:
      a=draw_policy(pol,w['h'],np.random.default_rng(subseed(sd,1)));o=outcome(w,a);fail=int(o['failure'].sum());tm=float(o['deadline'].sum());reserved=int(o['reserves'].sum());messages=int((6+o['reserves']+np.isfinite(w['initial']).sum((1,2))+(np.isfinite(w['reserve'])&MASK[a]).sum(1)).sum());history.extend(o['failure'].tolist())
      # Prespecified, non-overlapping five-job windows; fixed-look lower bound.
      # Valid only for independent deployment worlds, as explicitly simulated here.
      if len(history)>=5*HORIZON:
       k=int(sum(history));nn=len(history);lower=0. if k==0 else float(beta.ppf(DELTA/60,k,nn-k+1));alarm=lower>RISK;history=[]
     changed_actual=(scenario=='hidden_outage' and job>=23);rows.append(dict(seed=seed,scenario=scenario,method=method,job=job,renewal=due,reason=reason,admitted=deployed,paused=not deployed,upper=bound,completed_rounds=HORIZON if deployed else 0,failures=fail,training_time=tm,training_messages=messages*c['payload'],reserves=reserved,acquisition_time=co['time'],acquisition_messages=co['messages']*c['payload'],acquisition_rounds=co['rounds'],alarm=alarm,unannounced_changed_job=changed_actual,exposed_rounds=HORIZON if deployed and changed_actual and last<23 else 0))
    print('lifecycle',scenario,seed,method,'completed jobs',sum(x['admitted'] for x in rows[-60:]),flush=True)
 pd.DataFrame(rows).to_csv(OUT/'jobs.csv',index=False);(OUT/'renewals.json').write_text(json.dumps(events,indent=2));(OUT/'protocol.json').write_text(json.dumps(dict(jobs=JOBS,rounds_per_job=HORIZON,maximum_lifetime_jobs=TTL,maximum_renewals=MAX_RENEWALS,total_certificate_error=DELTA,renewal_error=DELTA/MAX_RENEWALS,alarm_error_per_look=DELTA/60,audit_units='Independent regenerative simulator episodes; payload and group-specific dropout affect response law.',status='No prospective guarantee under arbitrary unannounced drift; pause after failed renewal.',cost_unit='Normalized time and float32-payload message multiples; no physical execution claim.'),indent=2))
if __name__=='__main__':run()
