"""Four feature datasets, frozen train/development/test separation and CPU provenance."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from functools import lru_cache
import numpy as np,json,hashlib,subprocess
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data/expanded';RAW=ROOT/'data/expanded_raw'
NAMES=['har','spambase','shuttle','sensorless']
SOURCES={'spambase':(94,'10.24432/C53G6X'),'letter':(59,'10.24432/C5ZP40'),'pendigits':(81,'10.24432/C5MG6K'),'shuttle':(148,'10.24432/C5WS31'),'sensorless':(325,'10.24432/C5VP5F')}

def prepare():
 DATA.mkdir(exist_ok=True);rows=[]
 for name in NAMES:
  official=False
  if name=='digits':
   d=load_digits();X,y=d.data/16,d.target;X,Xt,y,yt=train_test_split(X,y,test_size=.25,stratify=y,random_state=19001)
  elif name=='har':
   X=np.loadtxt(RAW/name/'X_train.txt');y=np.loadtxt(RAW/name/'y_train.txt').astype(int)-1;Xt=np.loadtxt(RAW/name/'X_test.txt');yt=np.loadtxt(RAW/name/'y_test.txt').astype(int)-1;official=True
  elif name=='spambase':
   d=np.loadtxt(RAW/name/'spambase.data',delimiter=',');X,y=d[:,:-1],d[:,-1].astype(int);X,Xt,y,yt=train_test_split(X,y,test_size=.25,stratify=y,random_state=19001)
  elif name=='letter':
   d=np.loadtxt(RAW/name/'letter-recognition.data',delimiter=',',dtype=str);X=d[:,1:].astype(float);y=np.array([ord(x)-65 for x in d[:,0]]);X,Xt,y,yt=X[:16000],X[16000:],y[:16000],y[16000:];official=True
  elif name=='pendigits':
   a=np.loadtxt(RAW/name/'pendigits.tra',delimiter=',');b=np.loadtxt(RAW/name/'pendigits.tes',delimiter=',');X,y,Xt,yt=a[:,:-1],a[:,-1].astype(int),b[:,:-1],b[:,-1].astype(int);official=True
  elif name=='shuttle':
   raw=subprocess.check_output(['gzip','-dc',str(RAW/name/'shuttle.trn.Z')]);a=np.loadtxt(raw.decode().splitlines());b=np.loadtxt(RAW/name/'shuttle.tst');X,y,Xt,yt=a[:,:-1],a[:,-1].astype(int)-1,b[:,:-1],b[:,-1].astype(int)-1;official=True
  else:
   d=np.loadtxt(RAW/name/'Sensorless_drive_diagnosis.txt');X,y=d[:,:-1],d[:,-1].astype(int)-1;X,Xt,y,yt=train_test_split(X,y,test_size=.25,stratify=y,random_state=19001)
  # Per-class split retains very rare training classes instead of dropping them.
  rng=np.random.default_rng(19002);tr=[];va=[];rt=[]
  for k in np.unique(y):
   ix=rng.permutation(np.flatnonzero(y==k));nv=min(max(1,int(.15*len(ix))),max(0,len(ix)-2));nr=min(5,max(0,len(ix)-nv-1));va.extend(ix[:nv]);rt.extend(ix[nv:nv+nr]);tr.extend(ix[nv+nr:])
  tr=np.array(tr,int);va=np.array(va,int);rt=np.array(rt,int)
  sc=StandardScaler().fit(X[tr]);extra={}
  if name=='har':
   pc=PCA(n_components=48,svd_solver='full').fit(sc.transform(X[tr]));transform=lambda z:np.clip(pc.transform(sc.transform(z))/8,-5,5).astype('float32');extra={'pca_components':pc.components_,'pca_mean':pc.mean_}
  else:transform=lambda z:np.clip(sc.transform(z),-5,5).astype('float32')
  xx=transform(X[tr]);np.savez_compressed(DATA/(name+'.npz'),X=xx,y=y[tr],Xv=transform(X[va]),yv=y[va],Xr=transform(X[rt]),yr=y[rt],Xt=transform(Xt),yt=yt,train_ids=tr,val_ids=va,root_ids=rt,mean=sc.mean_,scale=sc.scale_,**extra)
  rows.append(dict(dataset=name,train=len(tr),validation=len(va),trusted_root=len(rt),test=len(yt),features=xx.shape[1],classes=len(np.unique(y)),official_test=official,train_counts=np.bincount(y[tr]).tolist(),test_counts=np.bincount(yt).tolist(),sha256=hashlib.sha256((DATA/(name+'.npz')).read_bytes()).hexdigest()))
 (DATA/'provenance.json').write_text(json.dumps({'datasets':rows,'sources':SOURCES,'partition':'24 synthetic label-shard clients in each feature dataset','preprocessing':'standardization and HAR PCA fitted only to client training rows, excluding development/root/test','split_seed':19001,'development_seed':19002},indent=2));print(json.dumps(rows,indent=2))

@lru_cache(None)
def get(name,seed):
 d=dict(np.load(DATA/(name+'.npz')));rng=np.random.default_rng(np.random.SeedSequence([seed,510]));order=np.argsort(d['y']+rng.uniform(0,.9,len(d['y'])));shards=np.array_split(order,48);rng.shuffle(shards);parts=[np.r_[shards[2*i],shards[2*i+1]] for i in range(24)]
 return d,parts

if __name__=='__main__':prepare()
