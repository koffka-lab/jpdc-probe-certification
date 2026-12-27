"""Run the versioned SQL services. Supply four SQLite libraries in version order.
Use --input /path/to/taxis.csv to reconstruct the compact integer input table.
No installation or network access is performed. Work counters use the SQLite C API.
"""
from pathlib import Path
from ctypes import CDLL, c_int as I, c_int64 as L, c_void_p as P, c_char_p as S, byref, POINTER
import sys, os, time, json, csv, hashlib, argparse, datetime, platform
from decimal import Decimal
import numpy as np

base=Path(__file__).resolve().parent
VERSIONS=['3.36.0','3.46.1','3.47.2','3.51.2']
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def integer_table(path):
    require(digest(path)=='08d6d71784dbaa2651fee37fc03389754194c05d72d2d19cbc2c799dea6ac09d','input CSV hash')
    def timestamp(s):
        return int((datetime.datetime.fromisoformat(s)-datetime.datetime(2019,3,1)).total_seconds())
    def cents(s):
        x=Decimal(s)*100
        require(x==int(x),s)
        return int(x)
    with open(path,encoding='utf-8') as f:
        return np.array([(timestamp(x['pickup']),timestamp(x['dropoff']),x['color']=='green',
                          cents(x['fare']),cents(x['total']),cents(x['distance']))
                         for x in csv.DictReader(f)],dtype='<i4')

class Engine:
    def __init__(self,path):
        dll=CDLL(str(Path(path).resolve()))
        prefix='sqlite3_' if hasattr(dll,'sqlite3_open') else 'vtksqlite_sqlite3_'
        def link(name,ret,*args):
            fn=getattr(dll,prefix+name);fn.argtypes=args;fn.restype=ret
            setattr(self,name,fn)
        for tag in ('libversion','sourceid'):link(tag,S)
        link('open',I,S,POINTER(P));link('close',I,P)
        link('exec',I,P,S,P,P,P);link('errmsg',S,P)
        link('prepare_v2',I,P,S,I,POINTER(P),P);link('step',I,P)
        link('bind_int',I,P,I,I);link('column_int64',L,P,I)
        link('reset',I,P);link('finalize',I,P);link('stmt_status',I,P,I,I)
        link('compileoption_get',S,I)
        self.meta={'version':self.libversion().decode(),'source_id':self.sourceid().decode().strip(),
                   'binary_sha256':digest(path),'prefix':prefix,'compile_options':[]}
        while True:
            opt=self.compileoption_get(len(self.meta['compile_options']))
            if not opt:break
            self.meta['compile_options'].append(opt.decode())
    def check(self,x):
        if x:raise RuntimeError(self.errmsg(self.db).decode())
    def setup(self,table,mask):
        self.db=P()
        self.check(self.open(b':memory:',byref(self.db)))
        def sql(s): self.check(self.exec(self.db,s.encode(),None,None,None))
        sql('CREATE TABLE trip(p INTEGER,d INTEGER,c INTEGER,f INTEGER,t INTEGER,m INTEGER);')
        sql('INSERT INTO trip VALUES '+','.join('(%d,%d,%d,%d,%d,%d)'%tuple(r) for r in table))
        for k,(key,value) in enumerate((('p','f'),('d','t'),('c,p','m'))):
            sql('CREATE INDEX i%d ON trip(%s%s)'%(k,key,','+value if mask&(1<<k) else ''))
        self.stmt=[]
        for k,(val,test) in enumerate([('f','p>=?1 AND p<?2'),('t','d>=?1 AND d<?2'),('m','p>=?1 AND p<?2 AND c=?3')]):
            h=P()
            # Bind each endpoint to its intended access path for an isolated index migration.
            q='SELECT coalesce(sum(%s),0) FROM trip INDEXED BY i%d WHERE %s'%(val,k,test)
            self.check(self.prepare_v2(self.db,q.encode(),-1,byref(h),None))
            self.stmt.append(h)
    def teardown(self):
        for h in self.stmt:self.check(self.finalize(h))
        self.check(self.close(self.db))
    def request(self,k,t,col):
        h=self.stmt[k];start=time.perf_counter_ns()
        self.check(self.bind_int(h,1,t-(3600,21600,86400)[k]))
        self.check(self.bind_int(h,2,t))
        if k==2:self.check(self.bind_int(h,3,col))
        if self.step(h)!=100:raise RuntimeError("missing aggregate")
        value=self.column_int64(h,0)
        if self.step(h)!=101:raise RuntimeError('extra result')
        self.check(self.reset(h))
        elapsed=time.perf_counter_ns()-start
        return value,self.stmt_status(h,4,1),elapsed

def reference(table,inputs):
    # An independent sorted-array range sum includes earlier events only.
    a=np.zeros((3,len(inputs)),np.int64)
    for k,(field,v,window) in enumerate(((0,3,3600),(1,4,21600),(0,5,86400))):
        for color in ([0,1] if k==2 else [None]):
            part=table if color is None else table[table[:,2]==color]
            inds=np.argsort(part[:,field])
            stamps=part[inds,field]
            vals=np.r_[0,part[inds,v].cumsum()]
            use=np.ones(len(inputs),bool) if color is None else inputs[:,2]==color
            t=inputs[use,0]
            a[k,use]=vals[np.searchsorted(stamps,t)]-vals[np.searchsorted(stamps,t-window)]
    return a
def execute(engine,table,inputs,mask,truth):
    engine.setup(table,mask)
    records=np.empty((3,len(inputs),3),dtype='<i8')
    for j,r in enumerate(inputs):
        for offset in range(3):
            k=(j+offset)%3
            v,s,t=engine.request(k,int(r[0]),int(r[2]))
            records[k,j]=(s,t,int(v!=truth[k,j]))
    engine.teardown()
    return records
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--libraries',nargs=4,required=True)
    ap.add_argument('--input',type=Path);ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    table=integer_table(a.input) if a.input else np.load(base/'inputs.npz')['table']
    require(table.shape==(6433,6),'shape')
    np.savez_compressed(a.out/'inputs.npz',table=table)
    cal=table[(table[:,0]>=86400)&(table[:,0]<14*86400)]
    test=table[table[:,0]>=14*86400]
    engines=[Engine(p) for p in a.libraries]
    require([e.meta['version'] for e in engines]==VERSIONS,'version order')
    metadata={'builds':[e.meta for e in engines],'python':platform.python_version(),
              'platform':platform.platform(),'numpy':np.__version__,'timer':str(time.get_clock_info('perf_counter'))}
    (a.out/'builds.json').write_text(json.dumps(metadata,indent=2)+'\n')
    train=execute(engines[0],table,cal,7,reference(table,cal))
    cutoff=np.sort(train[:,:,0],axis=1)[:,(95*len(cal)+99)//100-1]
    np.savez_compressed(a.out/'calibration.npz',steps=train[:,:,0],ns=train[:,:,1],wrong=train[:,:,2],cutoff=cutoff)
    print('Fixed calibration limits',cutoff,'count',len(cal),flush=True)
    truth=reference(table,test)
    order=np.random.default_rng(891923).permutation(32)
    rows=np.empty((32,3,len(test),3),dtype='<i8')
    for j in order:
        rows[j]=execute(engines[j//8],table,test,int(j%8),truth)
        print(j,VERSIONS[j//8],j%8,len(test),rows[j,:,:,2].sum(),flush=True)
    np.savez_compressed(a.out/'census.npz',steps=rows[:,:,:,0].astype('<i4'),wrong=rows[:,:,:,2].astype('u1'),order=order,answers=truth)
    # Divide times into small portable files to keep downloads modest.
    for i in range(4):
        np.savez_compressed(a.out/('time_%d.npz'%i),ns=rows[i*8:i*8+8,:,:,1])
    if (base/'census.npz').exists():
        for name,keys in [('inputs',['table']),('calibration',['steps','wrong','cutoff']),('census',['steps','wrong','order','answers'])]:
            with np.load(base/(name+'.npz')) as old,np.load(a.out/(name+'.npz')) as new:
                for k in keys:require(np.array_equal(old[k],new[k]),'Build-dependent difference in '+name+' '+k)
        print('All answers, work counters, cutoffs and error flags agree. Timings are excluded.')
if __name__=='__main__':main()
