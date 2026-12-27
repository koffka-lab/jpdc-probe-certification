"""Independent CPU build check, with the SQLite C binding from the companion study.
Default action audits saved counters and all answers without needing the four binaries.
Supply --libraries and a new --out directory to execute the upgrade experiment.
"""
import argparse, csv, json, hashlib, sys
from pathlib import Path
from collections import Counter
from ctypes import byref
import numpy as np

here = Path(__file__).resolve().parent
releases = here.parent / 'releases'
sys.dont_write_bytecode = True
sys.path.insert(0, str(releases))
from measure import Engine, VERSIONS, P, S, I, require

queries = [
    'SELECT COUNT(DISTINCT f) FROM fare WHERE p>=?1 AND p<?2',
    '''WITH recent AS (SELECT rowid AS id, c, f/100 AS bucket FROM trip
                         WHERE p>=?1 AND p<?2)
       SELECT COUNT(*) FROM recent a JOIN recent b
       ON a.c=b.c AND a.bucket=b.bucket AND a.id<b.id''',
    '''SELECT COALESCE(SUM(f),0) FROM
       (SELECT f, ROW_NUMBER() OVER
        (PARTITION BY c ORDER BY f DESC, rowid) AS pos
        FROM trip WHERE p>=?1 AND p<?2) WHERE pos<=3'''
]
windows = (86400,21600,86400)
names = ['distinct','pairs','top3']
weights = np.array([6,3,1], dtype=np.int64)

def data():
    with np.load(releases/'inputs.npz') as z:
        a = z['table'].astype(np.int64)
    require(a.shape==(6433,6), 'taxi table shape')
    p = a[:,0]
    order = np.argsort(p,kind='stable')
    samples = [order[(p[order]>=lo*86400)&(p[order]<hi*86400)][::4]
               for lo,hi in [(1,14),(14,31)]]
    require(max(p)<31*86400, 'March end')
    return a,samples

def reference(a,ids):
    answers = np.zeros((3,len(ids)),dtype=np.int64)
    p = a[:,0]
    for j,t in enumerate(p[ids]):
        day = a[(p>=t-86400)&(p<t)]
        answers[0,j] = len(set(day[:,3]))
        # Division truncates towards zero in SQLite, including negative fares.
        counts = Counter((int(c),int(int(f)/100))
                         for pickup,_,c,f,_,_ in day if pickup>=t-21600)
        answers[1,j] = sum(n*(n-1)//2 for n in counts.values())
        answers[2,j] = sum(sum(sorted(day[day[:,2]==colour,3],reverse=True)[:3])
                           for colour in (0,1))
    return answers

def run(e,a,ids):
    e.db=P()
    e.check(e.open(b':memory:',byref(e.db)))
    raw = lambda s:e.check(e.exec(e.db,s.encode(),None,None,None))
    raw('CREATE TABLE trip(p INTEGER,d INTEGER,c INTEGER,f INTEGER,t INTEGER,m INTEGER)')
    raw('INSERT INTO trip VALUES '+','.join('(%d,%d,%d,%d,%d,%d)'%tuple(r) for r in a))
    raw('CREATE TABLE fare(p INTEGER, f INTEGER)')
    raw('INSERT INTO fare SELECT p,f FROM trip ORDER BY rowid')
    raw('CREATE INDEX fare_value ON fare(f,p)')
    for k,fields in enumerate(['p,f','d,t','c,p,m']):
        raw('CREATE INDEX i%d ON trip(%s)'%(k,fields))
    out = np.empty((3,len(ids),2),dtype=np.int64)
    plans = {}
    for k,(query,window) in enumerate(zip(queries,windows)):
        h=P()
        e.check(e.prepare_v2(e.db,('EXPLAIN QUERY PLAN '+query).encode(),-1,byref(h),None))
        e.check(e.bind_int(h,1,int(a[ids[0],0])-window))
        e.check(e.bind_int(h,2,int(a[ids[0],0])))
        lines=[]
        while True:
            result=e.step(h)
            if result==101:break
            require(result==100, 'explain failed')
            lines.append([e.column_int64(h,0),e.column_int64(h,1),e.column_text(h,3).decode()])
        plans[names[k]]=lines
        e.check(e.finalize(h))
        e.check(e.prepare_v2(e.db,query.encode(),-1,byref(h),None))
        for j,t in enumerate(a[ids,0]):
            e.check(e.bind_int(h,1,int(t)-window))
            e.check(e.bind_int(h,2,int(t)))
            require(e.step(h)==100, 'missing answer')
            val=e.column_int64(h,0)
            require(e.step(h)==101, 'unexpected extra answer')
            e.check(e.reset(h))
            steps=e.stmt_status(h,4,1)
            require(steps>0,'VM steps')
            out[k,j]=[steps,val]
        e.check(e.finalize(h))
    e.check(e.close(e.db))
    return out,plans

def collect(paths,a,samples,out):
    from ctypes import CDLL
    builds=json.loads((releases/'builds.json').read_text())['builds']
    counts={}
    plans={}
    for i,path in enumerate(paths):
        e=Engine(path)
        require(e.meta==builds[i] and e.meta['version']==VERSIONS[i],
                'required version or binary hash mismatch: '+VERSIONS[i])
        lib=CDLL(str(Path(path).resolve()))
        e.column_text=getattr(lib,e.meta['prefix']+'column_text')
        e.column_text.restype=S
        e.column_text.argtypes=[P,I]
        if i==0:
            train,_=run(e,a,samples[0])
        census,plan=run(e,a,samples[1])
        counts[VERSIONS[i]]=census
        plans[VERSIONS[i]]=plan
    np.savez_compressed(out/'runs.npz',train=train,test=np.stack(list(counts.values())),
                         train_ids=samples[0],test_ids=samples[1])
    (out/'plans.json').write_text(json.dumps(plans,indent=2)+'\n')

def report(folder,a,samples):
    with np.load(folder/'runs.npz') as z:
        for key,x in zip(('train_ids','test_ids'),samples):
            require(np.array_equal(x,z[key]), 'window order')
        train,test=z['train'],z['test']
    require(train.shape==(3,len(samples[0]),2) and test.shape==(4,3,len(samples[1]),2),
            'counter dimensions')
    ref0,ref1=[reference(a,idx) for idx in samples]
    wrong_train=train[:,:,1]!=ref0
    wrong_test=test[:,:,:,1]!=ref1
    steps=test[:,:,:,0]
    cutoff=np.sort(train[:,:,0],axis=1)[:,(95*len(samples[0])+99)//100-1]
    failed=(steps>cutoff[None,:,None])|wrong_test
    totals=steps.sum(axis=2)
    exceed=failed.sum(axis=2)
    rows=[]
    n=len(samples[1])
    for i,v in enumerate(VERSIONS):
        aggregate=100*int(exceed[i]@weights)<=15*10*n
        accepted=aggregate and np.all(4*exceed[i]<=n)
        for k,name in enumerate(names):
            rows.append((v,name,n,cutoff[k],int(wrong_test[i,k].sum()),
                         int(exceed[i,k]),f'{exceed[i,k]/n:.8f}',
                         f'{totals[i,k]/n:.5f}',f'{100*(totals[i,k]/totals[0,k]-1):.5f}',
                         int((steps[i,k]!=steps[0,k]).sum()),
                         int((failed[i,k]!=failed[0,k]).sum()),'',''))
        rows.append((v,'weighted',n,'','','',f'{exceed[i]@weights/(10*n):.8f}',
                     f'{totals[i]@weights/(10*n):.5f}',
                     f'{100*((totals[i]@weights)/(totals[0]@weights)-1):.5f}',
                     '','',int(aggregate),int(accepted)))
    print('Calibration and evaluation inputs:',list(map(len,samples)))
    print('Checked',wrong_train.size+wrong_test.size,'answers. Errors:',
          int(wrong_train.sum()),int(wrong_test.sum()))
    return [('build','endpoint','inputs','work_limit','wrong','failed','failure_fraction',
             'mean_vm_steps','mean_change_pct_from_336','work_changed_from_336',
             'flags_changed_from_336','aggregate_pass','all_requirements_pass'),*rows]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--libraries',nargs=4)
    ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    require((args.out is None)==(args.libraries is None),'pass --out and --libraries together')
    require(hashlib.sha256((here/'PLAN.md').read_bytes()).hexdigest()==
            (here/'PLAN.sha256').read_text().split()[0],'plan hash')
    a,samples=data()
    out=args.out or here
    if args.out:
        out.mkdir(parents=True,exist_ok=False)
        collect(args.libraries,a,samples,out)
    rows=report(out,a,samples)
    if args.out:
        with open(out/'summary.csv','w',newline='') as f:
            csv.writer(f,lineterminator='\n').writerows(rows)
    if (here/'summary.csv').exists():
        with open(here/'summary.csv',newline='') as f:
            require(list(csv.reader(f))==[list(map(str,r)) for r in rows],'summary mismatch')
        if args.out:
            with np.load(out/'runs.npz') as x,np.load(here/'runs.npz') as y:
                require(x.files==y.files and all(np.array_equal(x[k],y[k]) for k in x.files),
                        'raw work or answers changed')
            require((here/'plans.json').read_bytes()==(out/'plans.json').read_bytes(),'plan difference')
        print('PASS. Archived comparison matched.')
if __name__=='__main__':main()
