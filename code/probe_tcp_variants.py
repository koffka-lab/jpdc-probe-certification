"""Matched Reno/BBR transport sensitivity; not a WAN congestion benchmark."""
import socket,struct,os,platform
from audit_design import *
from revision_tcp import System,stats
from outage_learning import Learner
OUT=AOUT/'tcp_variants';OUT.mkdir(exist_ok=True)
ORIGINAL_SOCKET=socket.socket
VARIANT='bbr';BUFFER=0;CONNECTION_FILE=None
class ConfiguredSocket(ORIGINAL_SOCKET):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs);self.owner_pid=os.getpid();self.calls=0
  if self.family in (socket.AF_INET,socket.AF_INET6) and self.type&15==socket.SOCK_STREAM:
   self.setsockopt(socket.IPPROTO_TCP,socket.TCP_CONGESTION,VARIANT.encode())
   if BUFFER:
    self.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,BUFFER);self.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,BUFFER)
   assert self.getsockopt(socket.IPPROTO_TCP,socket.TCP_CONGESTION,32).split(b'\0')[0].decode()==VARIANT
   self.record('configured')
 def record(self,event):
  if self.owner_pid!=os.getpid() or CONNECTION_FILE is None or self.family not in (socket.AF_INET,socket.AF_INET6):return
  try:
   raw=self.getsockopt(socket.IPPROTO_TCP,socket.TCP_INFO,104);vals=struct.unpack_from('=24I',raw,8)
   r=dict(event=event,pid=os.getpid(),fd=self.fileno(),variant=self.getsockopt(socket.IPPROTO_TCP,socket.TCP_CONGESTION,32).split(b'\0')[0].decode(),sndbuf=self.getsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF),rcvbuf=self.getsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF),state=raw[0],rtt_us=vals[15],cwnd_segments=vals[18],total_retrans=vals[23],unacked=vals[4],send_calls=self.calls)
   try:r.update(local=self.getsockname(),peer=self.getpeername())
   except OSError:pass
   fd=os.open(CONNECTION_FILE,os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600);os.write(fd,(json.dumps(r)+'\n').encode());os.close(fd)
  except OSError:pass
 def sendall(self,*args,**kwargs):
  result=super().sendall(*args,**kwargs);self.calls+=1
  if self.calls%50==0:self.record('sample')
  return result
 def close(self):
  if hasattr(self,'owner_pid'):self.record('close')
  return super().close()

def run(seed,variant,padding,buffer):
 global VARIANT,BUFFER,CONNECTION_FILE
 key=f'{seed}_{variant}_{padding}_{buffer}';path=OUT/f'{key}.json'
 if path.exists():return
 VARIANT=variant;BUFFER=buffer;CONNECTION_FILE=str(OUT/f'connections_{key}.jsonl');socket.socket=ConfiguredSocket;sy=System(seed,.002,padding);rows=[];order=np.random.default_rng([90403,seed,0 if variant=='reno' else 1,padding,buffer]).permutation(['reactive','target20','probe']).tolist()
 try:
  for method in order:
   net=Learner(sy.d,seed,False);w=worlds(200,[90401,seed],'shared_shocks');rng=np.random.default_rng([90402,seed]);a={'reactive':0.,'target20':.2,'probe':1.}[method];policy=(1-a)*REACT+a*CHEAP;rr=[];start=time.perf_counter()
   for j in range(200):
    row,_=sy.one(net,w,j,policy,rng,950000);row.update(round=j,method=method);rr.append(row)
   wall=time.perf_counter()-start;st=stats(rr);rows.append(dict(seed=seed,variant=variant,padding=padding,requested_buffer=buffer,method=method,rounds=len(rr),failure=float(np.mean([r['failure'] for r in rr])),wall=wall,mean_round_seconds=wall/len(rr),p99_round_seconds=float(np.quantile([r['total_seconds'] for r in rr],.99)),**{'audit_'+k:v for k,v in st.items()}));pd.DataFrame(rr).to_csv(OUT/f'rounds_{key}_{method}.csv',index=False)
  path.write_text(json.dumps(dict(seed=seed,variant=variant,padding=padding,requested_buffer=buffer,order=order,initialization=sy.initialization,rows=rows,scope='Single-host loopback; matched payload/buffer factorial; no shaped WAN delay/loss or bottleneck; fixed audit model; conditional risk certificates not inferred from this panel'),indent=2));print(key,[(r['method'],round(r['failure'],3),round(r['wall'],2)) for r in rows],flush=True)
 finally:sy.close();socket.socket=ORIGINAL_SOCKET

def report():
 rows=[r for p in OUT.glob('[0-9]*.json') for r in json.loads(p.read_text())['rows']];f=pd.DataFrame(rows);f.to_csv(OUT/'summary.csv',index=False);g=f.groupby(['variant','padding','requested_buffer','method']).agg(contracts=('seed','size'),failure=('failure','mean'),mean_ms=('mean_round_seconds',lambda x:1000*x.mean()),p99_ms=('p99_round_seconds',lambda x:1000*x.mean()),bytes=('audit_bytes','mean'),cpu=('audit_worker_cpu','mean'));g.to_csv(OUT/'means.csv');con=[]
 for p in OUT.glob('connections_*.jsonl'):
  vals=[json.loads(x) for x in p.read_text().splitlines()];q=pd.DataFrame(vals);con.append(dict(file=p.name,verified_variants=sorted(q.variant.unique()),max_retrans=int(q.total_retrans.max()),max_cwnd=int(q.cwnd_segments.max()),median_sample_rtt_us=float(q.loc[q.event=='sample','rtt_us'].median()),configured_sndbuf=sorted(q.sndbuf.unique().tolist()),configured_rcvbuf=sorted(q.rcvbuf.unique().tolist())))
 (OUT/'transport_checks.json').write_text(json.dumps(con,indent=2));print(g.to_string())
if __name__=='__main__':
 metadata=dict(kernel=platform.release(),default=Path('/proc/sys/net/ipv4/tcp_congestion_control').read_text().strip(),available=Path('/proc/sys/net/ipv4/tcp_available_congestion_control').read_text().strip(),allowed=Path('/proc/sys/net/ipv4/tcp_allowed_congestion_control').read_text().strip(),cap_eff=[x for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('CapEff')]);(OUT/'environment.json').write_text(json.dumps(metadata,indent=2))
 for seed in range(8200,8204):
  cases=list(product(['reno','bbr'],[32768,524288],[0,65536]))
  for i in np.random.default_rng([90404,seed]).permutation(len(cases)):run(seed,*cases[i])
 report()
