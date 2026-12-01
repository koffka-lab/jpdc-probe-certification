"""Controlled live TCP receipt-audit workload; not a real WAN measurement.

Eight sender processes deliver telemetry frames to one gateway. Missing-stratum
events are injected by a frozen indexed law. Outcome bits are received over TCP;
the controller never receives generating probabilities. Rate limiting is at the
application layer, not a kernel congestion-control experiment.
"""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']: os.environ[k]='1'
import socket, struct, json, time, multiprocessing as mp, hashlib
import numpy as np

FRAME=32768
RATE=100*1024*1024
CHUNK=256*1024

def recvall(s,n):
    b=bytearray()
    while len(b)<n:
        x=s.recv(min(n-len(b),CHUNK))
        if not x: raise EOFError('incomplete audit transfer')
        b.extend(x)
    return bytes(b)

def sendj(s,x):
    b=json.dumps(x,default=lambda y:y.item() if isinstance(y,np.generic) else y).encode();s.sendall(struct.pack('!I',len(b))+b)

def recvj(s):return json.loads(recvall(s,struct.unpack('!I',recvall(s,4))[0]))

def sender(pipe,e,c):
    server=socket.socket();server.bind(('127.0.0.1',0));server.listen(1)
    pipe.send(server.getsockname()[1]);s,_=server.accept();s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
    payload=bytes((np.arange(CHUNK,dtype=np.uint32)%251).astype(np.uint8))
    while True:
        q=recvj(s)
        if q['cmd']=='close':break
        i,start,n=q['i'],q['start'],q['n'];tick=time.perf_counter();cpu=time.process_time()
        rng=np.random.default_rng([8709,e['seed'],c,i]);rng.bit_generator.advance(start);u=rng.random(n)
        j=(u<e['p'][c]).astype(np.uint8)
        failure=u<(e['b'][c] if i==0 else e['q'][c])
        # Eight required stratum flags. An injected outage suppresses stratum 0;
        # other received content fills the fixed tariff-sized telemetry window.
        masks=np.where(failure,254,255).astype(np.uint8)
        units=int(n+int(j.sum())*(e['costs'][c][i]-1));nb=units*FRAME
        sendj(s,dict(n=n,units=units,bytes=nb));s.sendall(j.tobytes()+masks.tobytes())
        start_send=time.perf_counter();sent=0
        while sent<nb:
            part=payload[:min(CHUNK,nb-sent)];s.sendall(part);sent+=len(part)
            delay=start_send+sent/RATE-time.perf_counter()
            if delay>0:time.sleep(delay)
        sendj(s,dict(worker_cpu=time.process_time()-cpu,worker_wall=time.perf_counter()-tick))
    s.close();server.close()

class Network:
    def __init__(self,e):
        self.e=e;self.workers=[];self.sockets=[];self.records=[]
        t=time.perf_counter()
        for c in range(e['C']):
            parent,child=mp.Pipe();p=mp.Process(target=sender,args=(child,e,c));p.start();port=parent.recv()
            s=socket.create_connection(('127.0.0.1',port));s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
            self.workers.append(p);self.sockets.append(s)
        self.startup=time.perf_counter()-t
    def get(self,c,i,start,n):
        s=self.sockets[c];t=time.perf_counter();cpu=time.process_time()
        sendj(s,dict(cmd='get',i=i,start=start,n=n));meta=recvj(s)
        raw=recvall(s,2*n);j=np.frombuffer(raw[:n],np.uint8);masks=np.frombuffer(raw[n:],np.uint8)
        h=hashlib.sha256();left=meta['bytes']
        while left:
            z=recvall(s,min(left,CHUNK));h.update(z);left-=len(z)
        tail=recvj(s);wall=time.perf_counter()-t
        assert meta['units']==n+int(j.sum())*(self.e['costs'][c][i]-1)
        row=dict(c=c,i=i,start=start,n=n,j=int(j.sum()),k=int((masks!=255).sum()),
                 bytes=meta['bytes'],units=meta['units'],wall=wall,
                 gateway_cpu=time.process_time()-cpu,payload_sha256=h.hexdigest(),**tail)
        self.records.append(row);return row['j'],row['k']
    def close(self):
        for s in self.sockets:sendj(s,dict(cmd='close'));s.close()
        for p in self.workers:p.join(10);assert not p.is_alive() and p.exitcode==0

class LiveStream:
    def __init__(self,net,baseline):self.net=net;self.baseline=baseline;self.calls=[]
    def get(self,c,i,start,n):
        if i==0 and start==0 and n==self.net.e['prior'][c]:
            r=self.baseline[c];self.calls.append(dict(c=c,i=i,start=start,n=n,reused_baseline=True));return r['j'],r['k']
        out=self.net.get(c,i,start,n);self.calls.append(dict(self.net.records[-1],reused_baseline=False));return out
