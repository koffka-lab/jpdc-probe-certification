"""Real kernel MPTCP over N distinct, individually shaped veth links.

Management uses an unrelated TCP interface. Experimental packets remain within
the isolated client/server namespaces. TCP fallback is explicitly rejected for
MPTCP runs; socket subflow addresses and per-interface counters are retained.
"""
import socket,struct,json,sys,time,subprocess,hashlib,os,traceback,threading
PROTO=262;SOL=284
def exact(s,n):
 b=bytearray()
 while len(b)<n:
  x=s.recv(n-len(b))
  if not x:raise EOFError('truncated stream')
  b.extend(x)
 return bytes(b)
def sendj(s,o):
 b=json.dumps(o).encode();s.sendall(struct.pack('!I',len(b))+b)
def recvj(s):return json.loads(exact(s,struct.unpack('!I',exact(s,4))[0]))
def cmd(*args,check=True):
 r=subprocess.run(args,capture_output=True,text=True,timeout=90)
 if check and r.returncode:raise RuntimeError(str(args)+': '+r.stderr)
 return r.stdout
def ns(n,*args):return cmd('ip','netns','exec',n,*args)
def info(s):
 raw=s.getsockopt(SOL,1,128);flags=struct.unpack_from('=I',raw,8)[0]
 req=struct.pack('=IIII',16,0,0,256)+bytes(16*256)
 # Python getsockopt is limited to 1024 bytes; four subflows exceed that.
 import ctypes
 libc=ctypes.CDLL(None,use_errno=True);buf=ctypes.create_string_buffer(req);sz=ctypes.c_uint(len(req))
 if libc.getsockopt(s.fileno(),SOL,3,buf,ctypes.byref(sz)):
  raise OSError(ctypes.get_errno(),'MPTCP_SUBFLOW_ADDRS')
 data=buf.raw;_,count,kernel,user=struct.unpack_from('=IIII',data)
 addrs=[]
 for i in range(min(count,16)):
  off=16+i*user
  addrs.append(dict(local=socket.inet_ntoa(data[off+4:off+8]),remote=socket.inet_ntoa(data[off+132:off+136])))
 return dict(flags=flags,fallback=bool(flags&1),subflows=count,addresses=addrs,info_hex=raw.hex())
def counters(n):
 return {f'p{i}':{k:int(open(f'/sys/class/net/p{i}/statistics/{k}').read()) for k in ['tx_bytes','rx_bytes','tx_packets','rx_packets','tx_dropped','rx_dropped']} for i in range(1,n+1)}
def setup(n):
 for name in ['mc','ms']:cmd('ip','netns','del',name,check=False);cmd('ip','netns','add',name)
 for name in ['mc','ms']:
  ns(name,'ip','link','set','lo','up');ns(name,'sysctl','-qw','net.mptcp.enabled=1');ns(name,'sysctl','-qw','net.ipv4.conf.all.rp_filter=0');ns(name,'sysctl','-qw','net.ipv4.conf.default.rp_filter=0');ns(name,'ip','mptcp','limits','set','subflows',str(n-1),'add_addr_accepted',str(n-1))
 for i in range(1,n+1):
  cmd('ip','link','add','ca'+str(i),'type','veth','peer','name','sa'+str(i));cmd('ip','link','set','ca'+str(i),'netns','mc');cmd('ip','link','set','sa'+str(i),'netns','ms')
  for name,prefix,last in [('mc','ca',1),('ms','sa',2)]:
   ns(name,'ip','link','set',prefix+str(i),'name','p'+str(i));ns(name,'ip','addr','add',f'10.77.{i}.{last}/24','dev','p'+str(i));ns(name,'ip','link','set','p'+str(i),'up')
  if i>1:
   ns('mc','ip','rule','add','from',f'10.77.{i}.1','table',str(100+i))
   ns('mc','ip','route','add',f'10.77.{i}.0/24','dev',f'p{i}','table',str(100+i))
   ns('mc','ip','route','add','default','via',f'10.77.{i}.2','dev',f'p{i}','table',str(100+i))
   ns('ms','ip','mptcp','endpoint','add',f'10.77.{i}.2','dev',f'p{i}','signal')
 return dict(paths=n,kernel=os.uname().release,server=ns('ms','ip','-j','mptcp','endpoint','show'),limits=ns('mc','ip','mptcp','limits','show'))
def shape(n,mode):
 rates=[]
 for i in range(1,n+1):
  rate=8 if mode!='fixed_total' else 8/n;delay=5
  rates.append(rate)
  for name in ['mc','ms']:
   ns(name,'ip','link','set',f'p{i}','up')
   ns(name,'tc','qdisc','replace','dev',f'p{i}','root','netem','limit','1000','delay',f'{delay}ms','rate',f'{rate:g}mbit')
 return rates
def server(proto):
 s=socket.socket(socket.AF_INET,socket.SOCK_STREAM,PROTO if proto=='mptcp' else socket.IPPROTO_TCP);s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('0.0.0.0',31000));s.listen(1);s.settimeout(12);print('READY',flush=True)
 try:
  c,_=s.accept();c.settimeout(35)
  with c:
   while True:
    h=c.recv(4)
    if not h:break
    size=struct.unpack('!I',h+exact(c,4-len(h)))[0]
    data=exact(c,size);c.sendall(hashlib.sha256(data).digest())
 except (TimeoutError,EOFError,ConnectionError):pass
 finally:s.close()
def client(n,proto,mode,size):
 out=dict(paths=n,protocol=proto,condition=mode,payload_bytes=size,completed_bytes=0,success=False,digests_verified=0)
 s=socket.socket(socket.AF_INET,socket.SOCK_STREAM,PROTO if proto=='mptcp' else socket.IPPROTO_TCP);s.settimeout(20);t=time.monotonic();s.connect(('10.77.1.2',31000));out['connect_seconds']=time.monotonic()-t
 try:
  if proto=='mptcp':
   deadline=time.monotonic()+4
   while True:
    state=info(s)
    if state['fallback']:raise RuntimeError('MPTCP fell back to TCP')
    if state['subflows']==n:break
    if time.monotonic()>deadline:raise RuntimeError(f'Only {state["subflows"]} of {n} subflows established')
    time.sleep(.02)
   out['before_info']=state
  out['before_counters']=counters(n);out['setup_seconds']=time.monotonic()-t
  payload=bytes(range(256))*(size//2//256);t=time.monotonic()
  for phase in range(2):
   if phase==1:
    out['mid_counters']=counters(n)
    if mode=='fail_primary':
     cmd('ip','link','set','p1','down');out['failure_injected']=True;s.settimeout(5)
   p=time.monotonic();s.sendall(struct.pack('!I',len(payload))+payload);ack=exact(s,32)
   if ack!=hashlib.sha256(payload).digest():raise RuntimeError('receiver digest mismatch')
   out[f'phase_{phase}_seconds']=time.monotonic()-p;out['completed_bytes']+=len(payload);out['digests_verified']+=1
  out['success']=True
 except Exception as e:out['error']=repr(e)
 finally:
  out['transfer_seconds']=time.monotonic()-t;out['after_counters']=counters(n)
  if proto=='mptcp':
   try:out['after_info']=info(s)
   except Exception as e:out['info_error']=repr(e)
  s.close()
 print(json.dumps(out),flush=True)
def gateway():
 s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('0.0.0.0',9000));s.listen();print('GATEWAY_READY',flush=True)
 while True:
  c,_=s.accept()
  with c:
   try:
    r=recvj(c)
    if r['cmd']=='setup':o=setup(r['paths'])
    elif r['cmd']=='run':
     n=r['paths'];rates=shape(n,r['condition']);tick=time.monotonic()
     p=subprocess.Popen(['ip','netns','exec','ms','python3','/guest_agent.py','server',r['protocol']],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
     try:
      if p.stdout.readline().strip()!='READY':raise RuntimeError(p.stderr.read())
      x=ns('mc','python3','/guest_agent.py','client',str(n),r['protocol'],r['condition'],str(r.get('bytes',2097152)));o=json.loads(x)
     finally:
      try:p.wait(timeout=9)
      except subprocess.TimeoutExpired:p.kill();p.wait()
     o['run_seconds']=time.monotonic()-tick;o['rates_mbit']=rates;o['qdisc']=ns('mc','tc','-s','qdisc','show');o['kernel']=os.uname().release
    else:raise ValueError('unknown command')
    sendj(c,dict(ok=True,result=o))
   except Exception as e:sendj(c,dict(ok=False,error=repr(e),traceback=traceback.format_exc()))
if __name__=='__main__':
 if sys.argv[1]=='gateway':gateway()
 elif sys.argv[1]=='server':server(sys.argv[2])
 elif sys.argv[1]=='client':client(int(sys.argv[2]),sys.argv[3],sys.argv[4],int(sys.argv[5]))
