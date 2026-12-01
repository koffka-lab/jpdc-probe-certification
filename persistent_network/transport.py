import sys,time,socket,struct,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mptcp_revision'))
def request(obj,timeout=120):
 def read(s,n):
  b=bytearray()
  while len(b)<n:
   x=s.recv(n-len(b))
   if not x:raise EOFError('guest closed management stream')
   b.extend(x)
  return bytes(b)
 tick=time.perf_counter()
 with socket.create_connection(('127.0.0.1',19090),timeout=timeout) as s:
  b=json.dumps(obj).encode();s.sendall(struct.pack('!I',len(b))+b);length=struct.unpack('!I',read(s,4))[0];r=json.loads(read(s,length))
  if not r['ok']:raise RuntimeError(json.dumps(r))
  o=r['result'];o['_rpc_request_bytes']=4+len(b);o['_rpc_response_bytes']=4+length;o['_host_rpc_wall']=time.perf_counter()-tick;return o
class TransportFailure(RuntimeError):
 def __init__(self,record):self.record=record;super().__init__(str(record.get('error','transport failure')))
class Transport:
 def __init__(self,e):
  self.e=e;self.calls=[];self.begin=request(dict(cmd='begin',paths=e['paths'],C=e['C']))
 def get(self,c,i,start,n,stream=0,couple_actions=False):
  if not self.begin.get('ok'):raise TransportFailure(self.begin)
  t=time.perf_counter();r=request(dict(cmd='get',c=int(c),i=int(i),start=int(start),n=int(n),seed=self.e['seed'],sizes=self.e['sizes'],mix=self.e['mix'][c],costs=self.e['costs'][c],unit=self.e['unit'],target=self.e['target'],stream=stream,couple_actions=couple_actions,window=self.e.get('window',32)))
  r.update(c=int(c),i=int(i),start=int(start),n=int(n),stream=stream,host_wall=time.perf_counter()-t)
  self.calls.append(r)
  if not r.get('ok'):raise TransportFailure(r)
  return r['j'],r['k']
 def snapshot(self):return request(dict(cmd='snapshot'))
 def close(self):self.end=request(dict(cmd='end'))
class AuditStream:
 def __init__(self,net,baseline):self.net=net;self.baseline=baseline;self.calls=[]
 def get(self,c,i,start,n):
  if i==0 and start==0 and n==self.net.e['prior'][c]:return self.baseline[c]['j'],self.baseline[c]['k']
  out=self.net.get(c,i,start,n);self.calls.append(self.net.calls[-1]);return out

