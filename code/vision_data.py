"""Frozen real-image inputs; natural writer clients and image-hash leakage checks."""
from pathlib import Path
import gzip, hashlib, io, json, shutil
from functools import lru_cache
import numpy as np

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/vision_raw'; DATA=ROOT/'data/vision'
NAMES=['cifar10','fashion','femnist']

def digest(x): return hashlib.sha256(x.tobytes()).hexdigest()

def parquet_images(path):
    import pyarrow.parquet as pq
    t=pq.read_table(path)
    column='image' if 'image' in t.column_names else 'img'
    x=np.stack([np.array(Image.open(io.BytesIO(i['bytes']))) for i in t[column].to_pylist()])
    if x.ndim==3:x=x[:,None]
    else:x=x.transpose(0,3,1,2)
    return x,t

def prepare():
    import pyarrow.parquet as pq
    DATA.mkdir(exist_ok=True);provenance=[]
    for name in NAMES:
        rng=np.random.default_rng(19027); writer_info={}; xu=None; yu=None
        if name=='cifar10':
            x,t=parquet_images(RAW/'cifar10_train.parquet');y=np.asarray(t['label'])
            xt,t=parquet_images(RAW/'cifar10_test.parquet');yt=np.asarray(t['label']); ids=np.arange(len(y)); writers=np.zeros(len(y),int)
        elif name=='fashion':
            def idx(f,images):
                b=gzip.open(RAW/'fashion'/f,'rb').read();a=np.frombuffer(b,np.uint8,offset=16 if images else 8).copy()
                return a.reshape(-1,1,28,28) if images else a.astype(int)
            x=idx('train-images-idx3-ubyte.gz',True);y=idx('train-labels-idx1-ubyte.gz',False)
            xt=idx('t10k-images-idx3-ubyte.gz',True);yt=idx('t10k-labels-idx1-ubyte.gz',False);ids=np.arange(len(y));writers=np.zeros(len(y),int)
        else:
            # Choose writers before inspecting images, labels or learning outcomes.
            t=pq.read_table(RAW/'femnist.parquet',columns=['writer_id','character']);ww=np.array(t['writer_id']); yy=np.asarray(t['character']); u,c=np.unique(ww,return_counts=True)
            eligible=u[c>=100]; chosen=rng.permutation(eligible); selected=chosen[:240]; unseen=chosen[240:288]
            mask=np.isin(ww,np.r_[selected,unseen]); rows=np.flatnonzero(mask)
            import pyarrow as pa
            t=pq.read_table(RAW/'femnist.parquet').take(pa.array(rows)); images=np.stack([np.array(Image.open(io.BytesIO(i['bytes']))) for i in t['image'].to_pylist()])[:,None]
            w=ww[rows]; labels=yy[rows]; selected_rows=np.flatnonzero(np.isin(w,selected)); unseen_rows=np.flatnonzero(np.isin(w,unseen))
            xu,yu=images[unseen_rows],labels[unseen_rows]; unseen_ids=rows[unseen_rows]; unseen_writers=w[unseen_rows].astype('U')
            train=[];test=[]
            for writer in selected:
                ix=rng.permutation(np.flatnonzero(w==writer)); n=max(1,int(.2*len(ix)));test.extend(ix[:n]);train.extend(ix[n:])
            train=np.array(train);test=np.array(test)
            x,y,ids=images[train],labels[train],rows[train];xt,yt=images[test],labels[test]
            seen_test_ids=rows[test]; seen_test_writers=w[test].astype('U')
            writer_index={a:i for i,a in enumerate(selected)};writers=np.array([writer_index[a] for a in w[train]])
            writer_info=dict(source_rows=len(ww),source_writers=len(u),eligible_writers=len(eligible),selected_writers=selected.tolist(),unseen_writers=unseen.tolist(),selection_seed=19027)
        # Reserve development rows and a small explicitly privileged trusted root.
        tr=[];va=[];rt=[]
        for k in np.unique(y):
            ix=rng.permutation(np.flatnonzero(y==k));nv=max(1,int(.125*len(ix))) if name=='femnist' else max(1,int(.1*len(ix)))
            va.extend(ix[:nv]);rt.extend(ix[nv:nv+5]);tr.extend(ix[nv+5:])
        tr=np.array(tr);va=np.array(va);rt=np.array(rt)
        # Priority unseen test > seen/official test > development > root > train.
        # Exclude exact pixel duplicates across roles; never inspect test labels.
        forbidden=set(); dropped={}; kept={}
        arrays={'test':xt,'val':x[va],'root':x[rt],'train':x[tr]}
        if xu is not None:arrays={'unseen':xu,**arrays}
        for role,images in arrays.items():
            hashes=[digest(im) for im in images]; keep=np.array([i for i,h in enumerate(hashes) if h not in forbidden],int)
            kept[role]=keep;dropped[role]=len(images)-len(keep);forbidden.update(hashes)
        ti=kept['test']; vi=va[kept['val']];ri=rt[kept['root']];tri=tr[kept['train']]
        values=dict(X=x[tri],y=y[tri].astype('int64'),Xv=x[vi],yv=y[vi].astype('int64'),Xr=x[ri],yr=y[ri].astype('int64'),Xt=xt[ti],yt=yt[ti].astype('int64'),train_ids=ids[tri],val_ids=ids[vi],root_ids=ids[ri],writer=writers[tri])
        if name=='femnist':
            ui=kept['unseen'];values.update(Xu=xu[ui],yu=yu[ui].astype('int64'),unseen_ids=unseen_ids[ui],unseen_writer=unseen_writers[ui],test_ids=seen_test_ids[ti],test_writer=seen_test_writers[ti])
        else:values['test_ids']=ti
        # Only fixed [0,255] -> [-1,1] scaling; no fitted feature transform.
        np.savez_compressed(DATA/f'{name}.npz',**values)
        provenance.append(dict(dataset=name,train=len(tri),validation=len(vi),trusted_root=len(ri),test=len(ti),unseen_test=len(values.get('yu',[])),classes=int(max(y)+1),shape=list(x.shape[1:]),clients=240 if name=='femnist' else 24,excluded_cross_role_duplicates=dropped,writer_cohort=writer_info,sha256=digest(np.frombuffer((DATA/f'{name}.npz').read_bytes(),np.uint8))))
        print(name,provenance[-1],flush=True)
    (DATA/'provenance.json').write_text(json.dumps(provenance,indent=2))

@lru_cache(None)
def load_data(name):
    return dict(np.load(DATA/f'{name}.npz',allow_pickle=False))

@lru_cache(None)
def get(name,seed):
    d=load_data(name)
    if name=='femnist':
        # Randomly assign actual writers to network groups, independent of labels.
        order=np.random.default_rng(np.random.SeedSequence([seed,510])).permutation(240)
        parts=[np.flatnonzero(d['writer']==i) for i in order]
    else:
        rng=np.random.default_rng(np.random.SeedSequence([seed,510]));order=np.argsort(d['y']+rng.uniform(0,.9,len(d['y'])));shards=np.array_split(order,48);rng.shuffle(shards);parts=[np.r_[shards[2*i],shards[2*i+1]] for i in range(24)]
    assert min(map(len,parts))>0
    return d,parts

if __name__=='__main__':prepare()
