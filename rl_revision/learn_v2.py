import os
for x in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[x]='1'
from pathlib import Path
import gzip,json,time,pickle
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

def load(path,low=0,high=10**9):
 return [json.loads(gzip.decompress(p.read_bytes())) for p in sorted(Path(path).glob('*.json.gz')) if low<=int(p.name.split('.')[0])<high]

def fit(ds):
 X=[];R=[];NX=[];terminal=[]
 for d in ds:
  ss=d['states'];scale=d['L']
  for i,s in enumerate(ss):
   X.append(s['x']);last=i+1==len(ss);nextopt=d['opt'] if last else ss[i+1]['opt'];R.append(-(nextopt-s['opt'])/scale+(d['gain']*d['success'] if last else 0));NX.append(s['x'] if last else ss[i+1]['x']);terminal.append(last)
 X=np.array(X);R=np.array(R);NX=np.array(NX);terminal=np.array(terminal);y=R.copy()
 for it in range(24):
  model=ExtraTreesRegressor(n_estimators=48,min_samples_leaf=12,max_features=.8,random_state=20261130,n_jobs=1,max_depth=12);model.fit(X,y)
  nextq=model.predict(NX);y=R+(~terminal)*np.maximum(0,nextq)
 return model,dict(transitions=len(X),contracts=len(ds),iterations=24)

def evaluate(d,model,margin=-.01,mode='rl',factor=1):
 # All methods have identical evidence and source prefixes. Early stopping never deploys.
 extra=0.;idx=None;ss=d['states'];t0=time.perf_counter()
 for i,s in enumerate(ss):
  if mode in ['screen','rl_screen'] and s['screen']:idx=i;break
  if mode in ['rl','rl_screen']:
   if model.predict(np.array(s['x'])[None])[0]<margin:idx=i;break
  if mode=='forecast':
   if s['x'][29]>factor*min(s['x'][16],.2*(1-s['x'][3])):idx=i;break
  if mode=='fuzzy':
   risk_high=np.clip((s['x'][8]-.12)/.06,0,1); budget_low=np.clip((s['x'][3]-.1)/.6,0,1); poor_return=np.clip((s['x'][29]/max(.001,s['x'][16])-.2)/1.8,0,1)
   score=max(min(risk_high,poor_return),min(budget_low,poor_return))
   if score>factor:idx=i;break
  if mode=='threshold':
   # An empirical risk threshold, tuned exclusively on development contracts.
   if s['x'][8]>factor:idx=i;break
  if mode=='fraction':
   if s['x'][3]>=factor:idx=i;break
 elapsed=time.perf_counter()-t0
 if idx is None:opt=d['opt'];cpu=d['cpu'];success=d['success'];used=len(ss)
 else:opt=ss[idx]['opt'];cpu=ss[idx]['cpu'];success=False;used=idx+1
 if mode in ['rl','rl_screen','threshold','fraction','fuzzy','forecast']:cpu+=sum(s['feature_seconds'] for s in ss[:used])+elapsed
 if mode in ['screen','rl','rl_screen']:cpu+=ss[used-1]['screen_cpu'] if used else 0
 if success and d['L']*d.get('gain_lower',d['gain'])<opt+cpu/.002:success=False
 excess=opt+cpu/.002-success*d['L']*d['gain']
 return dict(excess=excess,success=success,optional=opt,cpu=cpu,stop=idx,net_per_round=excess/d['L'])

if __name__=='__main__':
 start=time.perf_counter();ds=load('rl_revision/development',2000,2192);validation=load('rl_revision/development',2192,2256);model,meta=fit(ds)
 for margin in [-.1,-.05,-.02,-.01,0,.01]:
  z=[evaluate(d,model,margin) for d in validation];print('margin',margin,'mean',np.mean([a['net_per_round'] for a in z]),'success',sum(a['success'] for a in z),flush=True)
 meta['fit_seconds']=time.perf_counter()-start
 Path('rl_revision/model.pkl').write_bytes(pickle.dumps(model));Path('rl_revision/train_metadata.json').write_text(json.dumps(meta))
 for mode in ['variance','screen','rl','rl_screen']:
  z=[evaluate(d,model,mode=mode) for d in validation];print(mode,'mean',np.mean([a['net_per_round'] for a in z]),'success',sum(a['success'] for a in z),'opt',np.mean([a['optional'] for a in z]),flush=True)
 for threshold in [.12,.14,.15,.16,.18]:
  z=[evaluate(d,model,mode='threshold',factor=threshold) for d in validation];print('threshold',threshold,'mean',np.mean([a['net_per_round'] for a in z]),'success',sum(a['success'] for a in z),flush=True)
 for fraction in [.1,.25,.5,.75]:
  z=[evaluate(d,model,mode='fraction',factor=fraction) for d in validation];print('fraction',fraction,'mean',np.mean([a['net_per_round'] for a in z]),'success',sum(a['success'] for a in z),flush=True)
