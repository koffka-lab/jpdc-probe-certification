"""Two real TCP relay queues, controlled packet erasures and receiver ACKs.

Single-host emulation; no MPTCP, kernel netem, cellular billing or field claim.
The gateway learns delivery from receiver acknowledgements, not a supplied label.
"""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import socket,struct,json,time,multiprocessing as mp,hashlib
import numpy as np
FRAME=4096
RATES=[125*1024**2,32*1024**2]
HEADER=struct.Struct('!IIII')

def readn(s,n):
    b=bytearray()
    while len(b)<n:
        x=s.recv(n-len(b))
        if not x:raise EOFError('truncated TCP exchange')
        b.extend(x)
    return bytes(b)
def sendj(s,x):
    b=json.dumps(x,default=lambda x:x.item() if isinstance(x,np.generic) else x).encode()
    s.sendall(struct.pack('!I',len(b))+b)
def recvj(s):return json.loads(readn(s,struct.unpack('!I',readn(s,4))[0]))
def listen(pipe):
    s=socket.socket();s.bind(('127.0.0.1',0));s.listen(1);pipe.send(s.getsockname()[1]);c,_=s.accept();c.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);return s,c

def receiver(pipe):
    listener,s=listen(pipe)
    while True:
        req=recvj(s)
        if req['cmd']=='close':break
        raw=readn(s,req['count']*FRAME);ack=[];cpu=time.process_time()
        for off in range(0,len(raw),FRAME):
            f=raw[off:off+FRAME];c,i,index,stage=HEADER.unpack_from(f)
            # Every forwarded frame is inspected. ACKs identify actually delivered
            # complete telemetry chunks; a relay cannot invent an ACK for a drop.
            digest=hashlib.sha256(f).digest();ack.append([index,stage,digest[:8].hex()])
        sendj(s,dict(ack=ack,cpu=time.process_time()-cpu,received_bytes=len(raw)))
    s.close();listener.close()

def uniforms(e,c,i,indices):
    # A shared component correlates path/cohort outages. Each indexed sequence is
    # iid in time; no independence of the two paths is assumed.
    end=int(max(indices))+1 if len(indices) else 0
    common=np.random.default_rng([9101,e['seed'],i]).random(end)
    local=np.random.default_rng([9102,e['seed'],c,i]).random(end)
    mix=np.random.default_rng([9103,e['seed'],i]).random(end)<e['shared']
    # Independent initial histories preserve the conditional cost-martingale
    # assumption. Recovery ranks can share shocks across contexts. In the local
    # component rank U/p couples primary loss with recovery difficulty.
    return local[indices],np.where(mix,common,local/e['p'][c])[indices]

def relay(pipe,e,path):
    rp,rc=mp.Pipe();worker=mp.Process(target=receiver,args=(rc,));worker.start();port=rp.recv()
    dst=socket.create_connection(('127.0.0.1',port));dst.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
    listener,src=listen(pipe)
    while True:
        req=recvj(src)
        if req['cmd']=='close':break
        tick=time.perf_counter();cpu=time.process_time();raw=readn(src,req['count']*FRAME)
        c,i=req['c'],req['i'];frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,FRAME)
        ids=np.array([HEADER.unpack_from(f)[2] for f in frames],dtype=int)
        stages=np.array([HEADER.unpack_from(f)[3] for f in frames],dtype=int)
        hist,recovery=uniforms(e,c,i,ids)
        if path==0:keep=hist>=e['p'][c]
        else:keep=(recovery>=e['q'][c]/e['p'][c]) | ((stages>=7)&(recovery>=e['b'][c]/e['p'][c]))
        accepted=frames[keep].tobytes();sendj(dst,dict(cmd='deliver',count=int(keep.sum())));dst.sendall(accepted);out=recvj(dst)
        # A separate FIFO service budget applies to all offered bytes, including
        # packets erased after entering this paid-link boundary.
        delay=tick+len(raw)/RATES[path]-time.perf_counter()
        if delay>0:time.sleep(delay)
        sendj(src,dict(ack=out['ack'],offered_bytes=len(raw),forwarded_bytes=len(accepted),
                      erased_frames=int((~keep).sum()),relay_cpu=time.process_time()-cpu,
                      receiver_cpu=out['cpu'],service_wall=time.perf_counter()-tick))
    sendj(dst,dict(cmd='close'));dst.close();worker.join(10);assert worker.exitcode==0
    src.close();listener.close()

class DualPath:
    def __init__(self,e):
        self.e=e;self.records=[];self.sockets=[];self.workers=[];tick=time.perf_counter()
        for path in [0,1]:
            p,c=mp.Pipe();w=mp.Process(target=relay,args=(c,e,path));w.start();port=p.recv()
            s=socket.create_connection(('127.0.0.1',port));s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
            self.sockets.append(s);self.workers.append(w)
        self.startup=time.perf_counter()-tick
    def exchange(self,path,c,i,ids,stages):
        if not len(ids):return dict(ack=[],offered_bytes=0,forwarded_bytes=0,erased_frames=0,relay_cpu=0.,receiver_cpu=0.,service_wall=0.)
        raw=bytearray(len(ids)*FRAME)
        for k,(index,stage) in enumerate(zip(ids,stages)):
            off=k*FRAME;HEADER.pack_into(raw,off,c,i,int(index),int(stage))
            # Actual representative fixed-size telemetry frames, not a byte count.
            raw[off+HEADER.size:off+FRAME]=bytes([(int(index)+int(stage))%251])*(FRAME-HEADER.size)
        s=self.sockets[path];sendj(s,dict(cmd='send',c=c,i=i,count=len(ids)));s.sendall(raw);r=recvj(s)
        assert r['offered_bytes']==len(raw)
        for index,stage,digest in r['ack']:
            f=HEADER.pack(c,i,index,stage)+bytes([(index+stage)%251])*(FRAME-HEADER.size)
            assert hashlib.sha256(f).digest()[:8].hex()==digest,'bad receiver ACK digest'
        return r
    def get(self,c,i,start,n):
        tick=time.perf_counter();ids=np.arange(start,start+n);primary=self.exchange(0,c,i,ids,np.zeros(n,int))
        delivered={x[0] for x in primary['ack']};missing=np.array([x for x in ids if int(x) not in delivered],int)
        copies=7 if i==0 else 1
        # A fixed redundant burst is launched before any backup acknowledgement,
        # so every copy is charged even when a first copy would suffice.
        bi=np.repeat(missing,copies);bs=np.tile(np.arange(1,copies+1),len(missing))
        backup=self.exchange(1,c,i,bi,bs);rescued={x[0] for x in backup['ack']}
        failures=sum(int(x) not in rescued for x in missing)
        row=dict(c=int(c),i=int(i),start=int(start),n=n,j=len(missing),k=int(failures),
                 primary_bytes=primary['offered_bytes'],backup_bytes=backup['offered_bytes'],
                 primary_forwarded=primary['forwarded_bytes'],backup_forwarded=backup['forwarded_bytes'],
                 primary_acks=len(delivered),backup_acks=len(rescued),
                 primary_erased=primary['erased_frames'],backup_erased=backup['erased_frames'],
                 worker_cpu=primary['relay_cpu']+primary['receiver_cpu']+backup['relay_cpu']+backup['receiver_cpu'],
                 elapsed=time.perf_counter()-tick)
        self.records.append(row);return row['j'],row['k']
    def close(self):
        for s in self.sockets:sendj(s,dict(cmd='close'));s.close()
        for p in self.workers:p.join(10);assert p.exitcode==0

def fingerprint(e):
    keys=['C','p','b','q','shared','config_id']
    return hashlib.sha256(json.dumps({k:e[k] for k in keys}|{'frame':FRAME,'rates':RATES,'retry':[7,1]},sort_keys=True).encode()).hexdigest()

class AuditStream:
    def __init__(self,net,baseline):self.net=net;self.baseline=baseline;self.calls=[]
    def get(self,c,i,start,n):
        if i==0 and start==0 and n==self.net.e['prior'][c]:return self.baseline[c]['j'],self.baseline[c]['k']
        out=self.net.get(c,i,start,n);self.calls.append(self.net.records[-1]);return out

def compatible(cache,e,epoch):
    return cache['fingerprint']==fingerprint(e) and epoch<cache['expires_epoch']
