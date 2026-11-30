"""Real CPU gradients under observed-action outage policies; no attack results reused."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor,as_completed
import argparse,json,time,hashlib
import numpy as np,pandas as pd
from contextlib import nullcontext
try:
 import torch
 from torch import nn
 from torch.nn.utils import parameters_to_vector,vector_to_parameters
except ModuleNotFoundError:
 torch=None
from vision_data import get as image_data
from expanded_data import get as feature_data
from outage_core import *
if torch is not None:torch.set_num_threads(1)
NAMES=['cifar10','fashion','femnist','har','spambase','shuttle','sensorless'];IMAGES=NAMES[:3]
OUT=R/'learning';OUT.mkdir(exist_ok=True)

def clip(v):return v*min(1.,1/(np.linalg.norm(v)+1e-15))
@lru_cache(None)
def data(name,seed):
 d,parts=(image_data if name in IMAGES else feature_data)(name,seed)
 # Training-derived equal-cardinality strata; no test outcomes enter this order.
 order=np.argsort([np.mean(d['y'][i]) for i in parts],kind='stable');return d,[parts[i] for i in order]

class Learner:
 def __init__(self,d,seed,image):
  self.image=image;self.c=int(max(d['y'])+1)
  if image:
   if torch is None:raise ImportError('PyTorch is required for image models; feature models use NumPy.')
   torch.manual_seed(seed+9137);c,h,w=d['X'].shape[1:];self.net=nn.Sequential(nn.Conv2d(c,8,5,stride=2,padding=2),nn.ReLU(),nn.Conv2d(8,16,5,stride=2,padding=2),nn.ReLU(),nn.Flatten(),nn.Linear(16*((h+3)//4)*((w+3)//4),64),nn.ReLU(),nn.Linear(64,self.c));self.v=parameters_to_vector(self.net.parameters()).detach().numpy().copy()
  else:
   self.d=d['X'].shape[1];self.h=32;rng=np.random.default_rng(seed+9137);self.v=np.r_[rng.normal(0,np.sqrt(2/self.d),self.d*32),np.zeros(32),rng.normal(0,np.sqrt(2/32),32*self.c),np.zeros(self.c)].astype('float32')
 def unpack(self):
  d,h,c=self.d,self.h,self.c;a=d*h;b=a+h;z=b+h*c;return self.v[:a].reshape(d,h),self.v[a:b],self.v[b:z].reshape(h,c),self.v[z:]
 def sync(self):
  if self.image:vector_to_parameters(torch.from_numpy(self.v),self.net.parameters())
 def logits(self,x):
  if self.image:return self.net(torch.from_numpy(x.astype('float32')).div_(127.5).sub_(1))
  W,b,V,a=self.unpack();return np.maximum(0,x@W+b)@V+a
 def grad(self,x,y):
  if self.image:
   self.net.zero_grad(set_to_none=True);nn.functional.cross_entropy(self.logits(x),torch.from_numpy(y)).backward();g=torch.cat([p.grad.reshape(-1) for p in self.net.parameters()]).detach().numpy().copy()
  else:
   W,b,V,a=self.unpack();z=x@W+b;r=np.maximum(0,z);l=r@V+a;p=np.exp(l-l.max(1,keepdims=True));p/=p.sum(1,keepdims=True);p[np.arange(len(y)),y]-=1;p/=len(y);dz=(p@V.T)*(z>0);g=np.r_[(x.T@dz).ravel(),dz.sum(0),(r.T@p).ravel(),p.sum(0)]
  return clip(g).astype('float32')
 def evaluate(self,x,y):
  self.sync();pred=[];loss=0.
  with (torch.no_grad() if torch is not None else nullcontext()):
   for a in range(0,len(y),512):
    l=self.logits(x[a:a+512]);yy=y[a:a+512]
    if self.image:loss+=float(nn.functional.cross_entropy(l,torch.from_numpy(yy),reduction='sum'));pp=l.argmax(1).numpy()
    else:
     ll=l-l.max(1,keepdims=True);loss+=float((np.log(np.exp(ll).sum(1))-ll[np.arange(len(yy)),yy]).sum());pp=l.argmax(1)
    pred.extend(pp)
  pred=np.array(pred);rec=np.array([np.mean(pred[y==k]==k) if np.any(y==k) else np.nan for k in range(self.c)])
  return dict(accuracy=float(np.mean(pred==y)),balanced_accuracy=float(np.nanmean(rec)),loss=loss/len(y),worst_class=float(np.nanmin(rec))),pred,rec

def run(task):
 name,method,regime,seed,eta,study=task;T=(300 if name in IMAGES else 60) if study=='development' else (600 if name in IMAGES else 120)
 key=f'{study}_{name}_{method}_{regime}_{seed}_lr{eta:g}';path=OUT/'individual'/f'{key}.json'
 if path.exists():return json.loads(path.read_text())
 start=time.perf_counter();begin_cpu=time.process_time();d,parts=data(name,seed);N=len(parts);gs=N//3;epoch=gs//2;net=Learner(d,seed,name in IMAGES);params=len(net.v);inv=np.zeros(N,int);recv=np.zeros(N,int);trace=[];checks=[];cpuclient=cpuagg=0.
 if study=='development':policy=deterministic(2);status='full_receipt_development'
 else:
  con=build_contract(seed,regime)
  if method=='envelope':
   en=build_envelope(seed,regime);policy=np.array(en['policy']);status=en['certificate']['status']
  else:policy=np.array(con['policies'][method]);status=con['certificates'].get(method,{}).get('status','not_certified_method')
 w=worlds(T,np.random.SeedSequence([seed,REGIMES.index(regime),501]),regime);act=draw_policy(policy,w['h'],np.random.default_rng(np.random.SeedSequence([seed,502])));out=outcome(w,act)
 target=json.loads((R/'learning_rates.json').read_text()).get('targets',{}).get(name) if study!='development' else None
 checkpoint=set([0]+list(range(60,T+1,60))) if name in IMAGES else set([0]+list(range(20,T+1,20)))
 role=('Xv','yv') if study=='development' else ('Xt','yt');cumulative=0.
 for t in range(T):
  if t in checkpoint:
   met,_,_=net.evaluate(d[role[0]],d[role[1]]);checks.append(dict(round=t,simulated_time=cumulative,**met))
  if t%epoch==0:
   irng=np.random.default_rng(np.random.SeedSequence([seed,t,510]));queues=[irng.permutation(np.arange(g*gs,(g+1)*gs)) for g in range(3)]
  initial=np.array([q[(t%epoch)*2:(t%epoch+1)*2] for q in queues]);rrng=np.random.default_rng(np.random.SeedSequence([seed,t,511]));backup=np.array([rrng.choice(np.setdiff1d(np.arange(g*gs,(g+1)*gs),initial[g])) for g in range(3)])
  amask=MASK[act[t]].copy();ok0=out['initial_ok'][t].copy();ok1=out['reserve_ok'][t].copy()
  if study=='development':amask[:]=False;ok0[:]=True;ok1[:]=False
  ids=list(initial.ravel())+[int(backup[g]) for g in np.flatnonzero(amask)];groups=list(np.repeat(np.arange(3),2))+list(np.flatnonzero(amask));ok=list(ok0.ravel())+[bool(ok1[g]) for g in np.flatnonzero(amask)]
  inv[ids]+=1;net.sync();grads=[];c0=time.process_time()
  for ident in ids:
   rng=np.random.default_rng(np.random.SeedSequence([seed,t,int(ident),520]));ix=rng.choice(parts[ident],min(32,len(parts[ident])),replace=False);grads.append(net.grad(d['X'][ix],d['y'][ix]))
  cpuclient+=time.process_time()-c0;U=np.array(grads);ok=np.array(ok);groups=np.array(groups);recv[np.array(ids)[ok]]+=1;c0=time.process_time()
  if method=='ipw':
   weights=(t+1)/(N*np.maximum(1,recv[np.array(ids)[ok]]));g=clip((U[ok]*weights[:,None]).sum(0)) if ok.any() else np.zeros(params)
  else:
   g=np.zeros(params,dtype='float32')
   for j in range(3):
    ix=ok&(groups==j)
    if ix.any():g+=U[ix].mean(0)/3
  net.v-=eta*g.astype('float32');cpuagg+=time.process_time()-c0
  counts=np.bincount(groups[ok],minlength=3);fail=bool(np.any(counts==0));deadline=4. if study=='development' else float(out['deadline'][t]);cumulative+=deadline
  finite0=np.isfinite(w['initial'][t]).sum();finite1=np.sum(np.isfinite(w['reserve'][t])&amask);uploads=int(finite0+finite1) if study!='development' else 6;accepted=int(ok.sum());late=uploads-accepted;assert late>=0
  trace.append(dict(round=t,history=int(w['h'][t]),action=int(act[t]),deadline=deadline,reserves=int(amask.sum()),invited=len(ids),received=accepted,g0=int(counts[0]),g1=int(counts[1]),g2=int(counts[2]),failure=fail,missing_mass=float(np.mean(counts==0)),wasted_gradients=int(len(ids)-accepted),late_uploads=late,bytes_down=len(ids)*(4*params+16),bytes_accepted=accepted*(4*params+16),bytes_late=late*(4*params+16),cumulative_time=cumulative))
 met,pred,rec=net.evaluate(d[role[0]],d[role[1]]);checks.append(dict(round=T,simulated_time=cumulative,**met));df=pd.DataFrame(trace);cp=pd.DataFrame(checks);extras={};unseen=np.array([],int)
 if name=='femnist' and study!='development':
  um,unseen,_=net.evaluate(d['Xu'],d['yu']);extras.update({f'unseen_{k}':v for k,v in um.items()});writer=[np.mean(pred[d['test_writer']==x]==d['yt'][d['test_writer']==x]) for x in np.unique(d['test_writer'])];extras.update(writer_macro=float(np.mean(writer)),writer_p10=float(np.quantile(writer,.1)))
 counts=np.bincount(d['y'],minlength=net.c);tail=counts<=np.quantile(counts,.25);extras['tail_recall']=float(np.nanmean(rec[tail]));fixed_time=1.8*T;before=cp[cp.simulated_time<=fixed_time];at=before.iloc[-1]
 reach=cp[cp.balanced_accuracy>=target] if target is not None else cp.iloc[:0]
 result=dict(key=key,dataset=name,method=method,regime=regime,seed=seed,eta=eta,study=study,rounds=T,clients=N,parameters=params,certificate_status=status,**met,**extras,failure=float(df.failure.mean()),missing_mass=float(df.missing_mass.mean()),received=float(df.received.mean()),reserves=float(df.reserves.mean()),simulated_time=cumulative,bytes=int(df.bytes_down.sum()+df.bytes_accepted.sum()+df.bytes_late.sum()),bytes_accepted=int(df.bytes_accepted.sum()),bytes_late=int(df.bytes_late.sum()),wasted_gradients=int(df.wasted_gradients.sum()),base_invitations_per_client=T*2/gs,min_invitations=int(inv.min()),max_invitations=int(inv.max()),min_receipts=int(recv.min()),max_receipts=int(recv.max()),matched_time_budget=fixed_time,matched_accuracy=float(at.balanced_accuracy),matched_observation_time=float(at.simulated_time),target=target,target_reached=bool(len(reach)),time_to_target=float(reach.simulated_time.iloc[0]) if len(reach) else None,cpu_client=cpuclient,cpu_aggregation=cpuagg,total_cpu=time.process_time()-begin_cpu,wall_seconds=time.perf_counter()-start)
 for folder in ['individual','models','rounds','checkpoints']:(OUT/folder).mkdir(exist_ok=True)
 if study!='development':
  np.savez_compressed(OUT/'models'/f'{key}.npz',params=net.v,predictions=pred,unseen_predictions=unseen,invited=inv,received=recv,class_recalls=rec);df.to_csv(OUT/'rounds'/f'{key}.csv',index=False)
 cp.to_csv(OUT/'checkpoints'/f'{key}.csv',index=False);path.write_text(json.dumps(result));return result

def execute(tasks,name,workers=5):
 rows=[];start=time.perf_counter()
 with ProcessPoolExecutor(max_workers=workers) as ex:
  futures=[ex.submit(run,t) for t in tasks]
  for f in as_completed(futures):
   rows.append(f.result())
   if len(rows)%10==0 or len(rows)==len(tasks):pd.DataFrame(rows).to_csv(OUT/name,index=False);print(name,len(rows),'/',len(tasks),'seconds',round(time.perf_counter()-start,1),flush=True)
 return pd.DataFrame(rows)

def develop():
 df=execute([(n,'long','shared_shocks',991,eta,'development') for n in NAMES for eta in [.1,.4,1.6,6.4,25.6]],'development.csv');rates={};targets={}
 for n,g in df.groupby('dataset'):
  best=g.sort_values('eta').loc[g.balanced_accuracy.idxmax()];rates[n]=float(best.eta);targets[n]=float(.8*best.balanced_accuracy)
 (R/'learning_rates.json').write_text(json.dumps(dict(rates=rates,targets=targets,selection='full-receipt development only; common across methods',development_sha256=hashlib.sha256((OUT/'development.csv').read_bytes()).hexdigest()),indent=2));print(rates,flush=True)

def main():
 lr=json.loads((R/'learning_rates.json').read_text())['rates'];execute([(n,m,r,s,lr[n],'main') for n in NAMES for m in METHODS for r in REGIMES for s in range(5)],'main.csv')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['develop','main','envelope']);a=p.parse_args();
 if a.action=='envelope':
  lr=json.loads((R/'learning_rates.json').read_text())['rates'];execute([(n,'envelope',r,s,lr[n],'main') for n in NAMES for r in REGIMES for s in range(5)],'envelope.csv')
 else:{'develop':develop,'main':main}[a.action]()
