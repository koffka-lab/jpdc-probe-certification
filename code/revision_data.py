"""Label-renumbering invariant client construction and training-feature strata."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from functools import lru_cache
from itertools import permutations
import json,hashlib,io,argparse
import numpy as np,pandas as pd
from sklearn.metrics import adjusted_rand_score
from vision_data import load_data
from expanded_data import get as feature_get
from outage_core import ROOT,R
NAMES=['cifar10','fashion','femnist','har','spambase','shuttle','sensorless'];IMAGES=NAMES[:3]

def representation(X):
 if X.ndim==2:return X.astype('float64')
 # Spatial means give a small, fixed label-free image representation.
 return np.stack([X[:,:,a:b,c:d].mean((2,3)) for a,b in zip(np.linspace(0,X.shape[2],5,dtype=int)[:-1],np.linspace(0,X.shape[2],5,dtype=int)[1:]) for c,d in zip(np.linspace(0,X.shape[3],5,dtype=int)[:-1],np.linspace(0,X.shape[3],5,dtype=int)[1:])],axis=2).reshape(len(X),-1)/255.

@lru_cache(maxsize=3)
def raw(name,cohort=-1):
 if name=='femnist' and cohort>=0:return dict(np.load(ROOT/'data/cohorts'/f'femnist_{cohort}.npz'))
 return load_data(name) if name in IMAGES else feature_get(name,0)[0]

def parts_for(d,seed,natural,legacy=False,labels=None):
 y=d['y'] if labels is None else labels;rng=np.random.default_rng(np.random.SeedSequence([seed,510]));features=representation(d['X'])
 if natural:
  order=rng.permutation(np.unique(d['writer']));parts=[np.flatnonzero(d['writer']==i) for i in order]
 else:
  classes=np.unique(y)
  if legacy:rank={c:int(c) for c in classes}
  else:
   centers={c:features[y==c].mean(0) for c in classes};ordered=sorted(classes,key=lambda c:(tuple(np.round(centers[c],12)),int(np.flatnonzero(y==c)[0])));rank={c:j for j,c in enumerate(ordered)}
  order=np.argsort(np.array([rank[c] for c in y])+rng.uniform(0,.9,len(y)));shards=np.array_split(order,48);rng.shuffle(shards);parts=[np.r_[shards[2*i],shards[2*i+1]] for i in range(24)]
 if legacy:scores=np.array([np.mean(y[p]) for p in parts])
 else:
  centroids=np.array([features[p].mean(0) for p in parts]);centered=centroids-centroids.mean(0);_,_,vt=np.linalg.svd(centered,full_matrices=False);axis=vt[0];axis*=1 if axis[np.argmax(np.abs(axis))]>=0 else -1;scores=centered@axis
 return [parts[i] for i in np.argsort(scores,kind='stable')]

@lru_cache(maxsize=4)
def get(name,seed,cohort=-1):
 d=raw(name,cohort);return d,parts_for(d,seed,name=='femnist')

def check():
 rows=[]
 for name in NAMES:
  d=raw(name);C=int(max(d['y'])+1)
  for seed in range(5):
   p=parts_for(d,seed,name=='femnist');old=parts_for(d,seed,name=='femnist',legacy=True)
   def groups(parts):
    z=np.zeros(len(d['y']),int);g=len(parts)//3
    for i,ix in enumerate(parts):z[ix]=i//g
    return z
   a=groups(p);b=groups(old)
   for k in range(10):
    perm=np.random.default_rng([seed,k,8102]).permutation(C);q=parts_for(d,seed,name=='femnist',labels=perm[d['y']]);oldq=parts_for(d,seed,name=='femnist',legacy=True,labels=perm[d['y']]);assert all(np.array_equal(i,j) for i,j in zip(p,q))
    rows.append(dict(dataset=name,seed=seed,permutation=k,new_ari=adjusted_rand_score(a,groups(q)),legacy_ari=adjusted_rand_score(b,groups(oldq)),new_changed_fraction=float(np.mean(a!=groups(q))),legacy_changed_fraction=float(np.mean(b!=groups(oldq)))))
  print('grouping checks',name,flush=True)
 pd.DataFrame(rows).to_csv(R/'revision/grouping_permutations.csv',index=False)

def cohorts(source):
 import pyarrow.parquet as pq,pyarrow as pa
 from PIL import Image
 out=ROOT/'data/cohorts';out.mkdir(exist_ok=True);t=pq.read_table(source,columns=['writer_id','character']);ww=np.asarray(t['writer_id']);labels=np.asarray(t['character']);u,n=np.unique(ww,return_counts=True);old=json.loads((ROOT/'data/vision/provenance.json').read_text())[2]['writer_cohort'];exclude=set(old['selected_writers']+old['unseen_writers']);eligible=np.array([x for x in u[n>=100] if x not in exclude]);order=np.random.default_rng(89021).permutation(eligible);assert len(order)>=5*288
 wanted=order[:1440];ix=np.flatnonzero(np.isin(ww,wanted));big=pq.read_table(source).take(pa.array(ix));images=np.stack([np.asarray(Image.open(io.BytesIO(v['bytes']))) for v in big['image'].to_pylist()])[:,None];writer=ww[ix];yy=labels[ix];records=[]
 for cohort in range(5):
  dest=out/f'femnist_{cohort}.npz';seen=order[cohort*288:cohort*288+240];unseen=order[cohort*288+240:(cohort+1)*288];rng=np.random.default_rng([89022,cohort]);train=[];val=[];test=[]
  for ident in seen:
   rows=rng.permutation(np.flatnonzero(writer==ident));nt=max(1,int(.2*len(rows)));nv=max(1,int(.1*(len(rows)-nt)));test.extend(rows[:nt]);val.extend(rows[nt:nt+nv]);train.extend(rows[nt+nv:])
  roles={'unseen':np.flatnonzero(np.isin(writer,unseen)),'test':np.array(test),'val':np.array(val),'train':np.array(train)};forbidden=set();kept={};removed={}
  for role,ii in roles.items():
   hashes=[hashlib.sha256(images[j].tobytes()).digest() for j in ii];keep=np.array([j for j,h in zip(ii,hashes) if h not in forbidden],int);kept[role]=keep;removed[role]=len(ii)-len(keep);forbidden.update(hashes)
  tr,va,te,un=[kept[k] for k in ['train','val','test','unseen']];mapping={x:j for j,x in enumerate(seen)}
  np.savez_compressed(dest,X=images[tr],y=yy[tr].astype('int64'),Xv=images[va],yv=yy[va].astype('int64'),Xr=images[:0],yr=np.array([],dtype='int64'),Xt=images[te],yt=yy[te].astype('int64'),Xu=images[un],yu=yy[un].astype('int64'),train_ids=ix[tr],val_ids=ix[va],root_ids=np.array([],int),test_ids=ix[te],unseen_ids=ix[un],writer=np.array([mapping[x] for x in writer[tr]]),test_writer=writer[te].astype('U'),unseen_writer=writer[un].astype('U'))
  records.append(dict(cohort=cohort,train=len(tr),validation=len(va),test=len(te),unseen_test=len(un),seen_writers=seen.tolist(),unseen_writers=unseen.tolist(),removed=removed,sha256=hashlib.sha256(dest.read_bytes()).hexdigest()));print('cohort',cohort,len(tr),flush=True)
 (out/'provenance.json').write_text(json.dumps(records,indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['check','cohorts']);p.add_argument('--source');a=p.parse_args();check() if a.action=='check' else cohorts(a.source)
