"""New grouping, equal-confidence policies and matched received-count learning."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import json,time,argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
import numpy as np,pandas as pd
from outage_learning import Learner
from revision_data import get as data,NAMES,IMAGES
from revision_core import *
OUT=V/'learning';OUT.mkdir(exist_ok=True)

def run(task):
 name,method,regime,seed,eta,cohort,auditseed,match=task[:8];isolated=len(task)>8;networkseed,modelseed=task[8:] if isolated else (seed,seed);T=600 if name in IMAGES else 120;key=f'{name}_{method}_{regime}_s{seed}_c{cohort}_a{auditseed}_{match}'+(f'_n{networkseed}_i{modelseed}' if isolated else '');path=OUT/'individual'/f'{key}.json'
 if path.exists():return json.loads(path.read_text())
 start=time.perf_counter();d,parts=data(name,0 if isolated else seed,cohort);N=len(parts);gs=N//3;epoch=gs//2;net=Learner(d,modelseed,name in IMAGES);P=len(net.v);info=build(auditseed,regime)['methods'][method];policy=np.array(info['policy']);trace=[];checks=[];inv=np.zeros(N,int);recv=np.zeros(N,int);selected=np.zeros(N,int);cpu=0.
 if match!='none':policy=deterministic(ACTIONS.index((4.,7)))
 w=worlds(T,np.random.SeedSequence([networkseed,REGIMES.index(regime),cohort+1,2501]),regime);act=draw_policy(policy,w['h'],np.random.default_rng([networkseed,cohort+1,2502]));o=outcome(w,act);cumulative=0.;every=60 if name in IMAGES else 20
 for t in range(T):
  if t%every==0:met,_,_=net.evaluate(d['Xt'],d['yt']);checks.append(dict(round=t,simulated_time=cumulative,**met))
  if t%epoch==0:
   rng=np.random.default_rng([networkseed,t,2510]);queues=[rng.permutation(np.arange(g*gs,(g+1)*gs)) for g in range(3)]
  initial=np.array([q[(t%epoch)*2:(t%epoch+1)*2] for q in queues]);rng=np.random.default_rng([networkseed,t,2511]);backup=np.array([rng.choice(np.setdiff1d(np.arange(g*gs,(g+1)*gs),initial[g])) for g in range(3)]);mask=MASK[act[t]];ids=np.r_[initial.ravel(),backup[mask]].astype(int);groups=np.r_[np.repeat(np.arange(3),2),np.flatnonzero(mask)];physical=np.r_[o['initial_ok'][t].ravel(),o['reserve_ok'][t,mask]];ok=physical.copy();inv[ids]+=1;recv[ids[physical]]+=1
  if match!='none':
   indices=np.flatnonzero(physical);rng=np.random.default_rng([networkseed,t,2512]);indices=rng.permutation(indices);k=min(3,len(indices));keep=[]
   if match=='coverage':
    for g in range(3):
     candidates=indices[groups[indices]==g]
     if len(candidates):keep.append(int(candidates[0]))
    keep=(keep+[int(i) for i in indices if i not in keep])[:k]
   else:keep=indices[:k].tolist()
   ok[:]=False;ok[keep]=True
  selected[ids[ok]]+=1;net.sync();grads=[];tick=time.process_time()
  for ident in ids:
   rng=np.random.default_rng([networkseed,t,int(ident),cohort+1,2520]);ix=rng.choice(parts[ident],min(32,len(parts[ident])),replace=False);grads.append(net.grad(d['X'][ix],d['y'][ix]))
  U=np.array(grads);G=np.zeros(P,dtype='float32')
  for g in range(3):
   take=ok&(groups==g)
   if take.any():G+=U[take].mean(0)/3
  net.v-=eta*G;cpu+=time.process_time()-tick;counts=np.bincount(groups[ok],minlength=3);physicalcounts=np.bincount(groups[physical],minlength=3);uploads=np.isfinite(w['initial'][t]).sum()+np.sum(np.isfinite(w['reserve'][t])&mask);late=int(uploads-physical.sum());cumulative+=DEAD[act[t]]
  trace.append(dict(round=t,history=int(w['h'][t]),action=int(act[t]),deadline=float(DEAD[act[t]]),reserves=int(mask.sum()),invited=len(ids),physical_received=int(physical.sum()),selected=int(ok.sum()),g0=counts[0],g1=counts[1],g2=counts[2],physical_g0=physicalcounts[0],physical_g1=physicalcounts[1],physical_g2=physicalcounts[2],failure=bool(np.any(counts==0)),physical_failure=bool(np.any(physicalcounts==0)),mass_squared=float(np.mean(counts==0)**2),bytes=int((len(ids)+uploads)*(4*P+16)),late=late,wasted=int(len(ids)-ok.sum()),cumulative_time=cumulative))
 met,pred,rec=net.evaluate(d['Xt'],d['yt']);checks.append(dict(round=T,simulated_time=cumulative,**met));df=pd.DataFrame(trace);cp=pd.DataFrame(checks);extras={};up=np.array([],int)
 if name=='femnist':
  um,up,_=net.evaluate(d['Xu'],d['yu']);writer=np.array([np.mean(pred[d['test_writer']==x]==d['yt'][d['test_writer']==x]) for x in np.unique(d['test_writer'])]);extras=dict(unseen_balanced_accuracy=um['balanced_accuracy'],writer_macro=float(writer.mean()),writer_p10=float(np.quantile(writer,.1)))
 freq=np.bincount(d['y'],minlength=net.c);tail=freq<=np.quantile(freq,.25);at=cp[cp.simulated_time<=1.8*T].iloc[-1];acq=info['acquisition'];result=dict(key=key,dataset=name,method=method,regime=regime,seed=seed,cohort=cohort,audit_seed=auditseed,network_seed=networkseed,model_seed=modelseed,isolated_variance=isolated,match=match,eta=eta,rounds=T,clients=N,parameters=P,admitted=bool(info['admitted']) if match=='none' else False,certificate_upper=info['upper'] if match=='none' else 1.,**met,**extras,tail_recall=float(np.nanmean(rec[tail])),failure=float(df.failure.mean()),mass_squared=float(df.mass_squared.mean()),simulated_time=cumulative,bytes=int(df.bytes.sum()),received=float(df.physical_received.mean()),selected=float(df.selected.mean()),wasted=int(df.wasted.sum()),matched_accuracy=float(at.balanced_accuracy),audit_time=acq['time'] if match=='none' else 0,audit_bytes=acq['messages']*(4*P+16) if match=='none' else 0,audit_rounds=acq['rounds'] if match=='none' else 0,admitted_deployment_rounds=T if info['admitted'] and match=='none' else 0,cpu=cpu,wall=time.perf_counter()-start)
 for f in ['individual','models','rounds','checkpoints']:(OUT/f).mkdir(exist_ok=True)
 np.savez_compressed(OUT/'models'/f'{key}.npz',params=net.v,predictions=pred,unseen_predictions=up,class_recalls=rec,invited=inv,received=recv,selected=selected);df.to_csv(OUT/'rounds'/f'{key}.csv',index=False);cp.to_csv(OUT/'checkpoints'/f'{key}.csv',index=False);path.write_text(json.dumps(result));return result

def execute(tasks,filename):
 rows=[];start=time.perf_counter()
 with ProcessPoolExecutor(max_workers=int(os.environ.get("REVISION_WORKERS","5"))) as ex:
  for f in as_completed([ex.submit(run,t) for t in tasks]):
   rows.append(f.result())
   if len(rows)%20==0 or len(rows)==len(tasks):pd.DataFrame(rows).to_csv(OUT/filename,index=False);print(filename,len(rows),'/',len(tasks),'seconds',round(time.perf_counter()-start,1),flush=True)

def main(action):
 lr=json.loads((R/'learning_rates.json').read_text())['rates']
 if action=='main':tasks=[(n,m,r,s,lr[n],-1,s,'none') for n in NAMES for m in METHODS2 for r in REGIMES for s in range(5)]
 elif action=='cohorts':tasks=[('femnist',m,'shared_shocks',s,lr['femnist'],c,a,'none') for c in range(5) for a in range(3) for m in ['cheap9','direct_reactive','mass9'] for s in range(5)]
 elif action=='variance':tasks=[('femnist',m,'shared_shocks',0,lr['femnist'],0,a,'none',n,i) for a in range(3) for n in range(3) for i in range(3) for m in ['cheap9','direct_reactive']]
 else:tasks=[(n,'cheap9','shared_shocks',s,lr[n],-1,s,match) for n in NAMES for s in range(5) for match in ['coverage','random']]
 execute(tasks,action+'.csv')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['main','cohorts','matched','variance']);a=p.parse_args();main(a.action)
