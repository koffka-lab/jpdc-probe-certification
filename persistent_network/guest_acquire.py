"""Live MPTCP chunk/ACK episodes for certification acquisition.

Outcomes are measured ACK deadlines. Randomness chooses workload sizes only;
there is no generated Bernoulli outcome or application packet erasure.
"""
import socket,struct,json,sys,time,subprocess,hashlib,os,traceback,threading,random
from guest_agent import exact,sendj,recvj,cmd,ns,info,counters,setup
FRAME=4096
def server_one(port):
 s=socket.socket(socket.AF_INET,socket.SOCK_STREAM,262);s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('0.0.0.0',port));s.listen(1)
 print('READY',port,flush=True);c,_=s.accept();c.settimeout(120);c.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
 current=None;seen=0;logical_hash=None;committed=0;cancelled=0
 try:
  with c:
   while True:
    h=c.recv(4)
    if not h:break
    n=struct.unpack('!I',h+exact(c,4-len(h)))[0]
    if n==0:break
    b=exact(c,n)
    job,part,total,flag=struct.unpack_from('!IIII',b)
    if flag==2:
     if current!=job or seen>=total:raise RuntimeError('invalid cancellation')
     current=None;seen=0;logical_hash=None;cancelled+=1
    else:
     if current is None:
      if part!=0:raise RuntimeError('missing first chunk')
      current=job;seen=0;logical_hash=hashlib.sha256()
     if current!=job or part!=seen:raise RuntimeError('out-of-order application chunk')
     logical_hash.update(b);seen+=1
     if flag==1:
      if seen!=total:raise RuntimeError('incomplete application commit')
      committed+=1;current=None;seen=0;logical_hash=None
    # Hash/ACK only after framing validation and commit/discard processing.
    c.sendall(hashlib.sha256(b).digest())
 except (TimeoutError,EOFError,ConnectionError):pass
 finally:s.close()
def server(C):
 ts=[threading.Thread(target=server_one,args=(32000+c,)) for c in range(C)]
 for t in ts:t.start()
 for t in ts:t.join()

def transmit_window(s,count,jobid,index,tick,deadline,window):
 from collections import deque
 condition=threading.Condition();expected=deque();finished=False;fail=[];acks=0;last=0.
 def receive():
  nonlocal acks,last
  try:
   while True:
    with condition:
     while not expected and not finished:condition.wait()
     if not expected and finished:return
     digest=expected[0]
    ack=exact(s,32)
    if ack!=digest:raise RuntimeError('bad payload digest')
    with condition:
     expected.popleft();acks+=1;last=time.monotonic()-tick;condition.notify_all()
  except Exception as ex:
   with condition:fail.append(ex);condition.notify_all()
 reader=threading.Thread(target=receive,daemon=True);reader.start();sent=0
 try:
  for part in range(count):
   with condition:
    while len(expected)>=window and not fail:
     remaining=deadline-(time.monotonic()-tick)
     if remaining<=0:break
     condition.wait(timeout=remaining)
    if fail:raise fail[0]
    if part and time.monotonic()-tick>=deadline:break
    head=struct.pack('!IIII',jobid,part,count,int(part==count-1));body=head+bytes([(index+part)%251])*(FRAME-len(head))
    expected.append(hashlib.sha256(body).digest());condition.notify_all()
   s.sendall(struct.pack('!I',FRAME)+body);sent+=1
 finally:
  with condition:finished=True;condition.notify_all()
 reader.join(timeout=8)
 if reader.is_alive():raise TimeoutError('ACK drain timeout')
 if fail:raise fail[0]
 if acks!=sent:raise RuntimeError('ACK count mismatch')
 return sent,acks,last

def child(n,C):
 sockets=[];states=[];mission=None;t=time.monotonic();before=counters(n)
 try:
  for c in range(C):
   s=socket.socket(socket.AF_INET,socket.SOCK_STREAM,262);s.settimeout(5);s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);s.connect(('10.77.1.2',32000+c));sockets.append(s)
   until=time.monotonic()+8
   while True:
    x=info(s)
    if x['fallback']:raise RuntimeError('TCP fallback')
    if x['subflows']==n:break
    if time.monotonic()>until:raise RuntimeError('incomplete MPTCP subflows: '+str(x))
    time.sleep(.01)
   states.append(x)
  print(json.dumps(dict(ok=True,startup=time.monotonic()-t,before=before,after=counters(n),states=states)),flush=True)
  jobid=0
  for line in sys.stdin:
   r=json.loads(line)
   if r['cmd']=='close':break
   if r['cmd']=='mission_start':
    from mission import Mission
    mission=Mission(r);print(json.dumps(dict(ok=True,**mission.status())),flush=True);continue
   if r['cmd']=='mission_status':
    print(json.dumps(dict(ok=True,**mission.status())),flush=True);continue
   if r['cmd']=='mission_policy':
    print(json.dumps(dict(ok=True,**mission.set_policy(r['epoch'],r['success']))),flush=True);continue
   if r['cmd']=='mission_finish':
    print(json.dumps(dict(ok=True,mission=mission.close())),flush=True);mission=None;continue
   if r['cmd']=='snapshot':
    print(json.dumps(dict(ok=True,counters=counters(n),states=[info(x) for x in sockets])),flush=True);continue
   start=time.monotonic();cpu=time.process_time();before=counters(n);rows=[];s=sockets[r['c']];payload_bytes=0;control_bytes=0
   for index in range(r['start'],r['start']+r['n']):
    if mission is not None and time.monotonic()-mission.origin>=r.get('epoch_end',float('inf')):break
    # Indexed workloads are shared across comparators; MPTCP timing remains live.
    key=0 if r.get('couple_actions',False) else r['i']
    u=random.Random(f"{r['seed']}:{r['c']}:{r.get('stream',0)}:{key}:{index}").random()
    count=r['sizes'][0] if u<r['mix'][0] else r['sizes'][1] if u<sum(r['mix'][:2]) else r['sizes'][2]
    action=r['i']
    if action==2:action=int(random.Random(f"choice:{r['seed']}:{r['c']}:{index}").random()<r['target'])
    deadline=r['unit']*r['costs'][action];tick=time.monotonic();sent=0;j=None;last=0.;acks=0
    sent,acks,last=transmit_window(s,count,jobid,index,tick,deadline,r.get('window',32))
    complete=sent==count;j=int(not complete or last>r['unit']);k=int(not complete or last>deadline)
    if not complete:
     # Cancellation travels on the same stream after all sent chunks have ACKs.
     # It acknowledges discarding the partial logical record before the next job.
     b=struct.pack('!IIII',jobid,0,count,2);s.sendall(struct.pack('!I',len(b))+b);ack=exact(s,32)
     if ack!=hashlib.sha256(b).digest():raise RuntimeError('bad cancellation ACK')
     control_bytes+=4+len(b)
    elapsed=time.monotonic()-tick;payload_bytes+=sent*FRAME;control_bytes+=4*sent
    rows.append(dict(index=index,action=action,chunks=count,sent=sent,j=j,k=k,ack_elapsed=last,elapsed=elapsed,deadline=deadline,payload_acks=acks,cancelled=not complete));jobid+=1
   after=counters(n)
   print(json.dumps(dict(ok=True,rows=rows,requested_n=r['n'],window_expired=len(rows)<r['n'],j=sum(x['j'] for x in rows),k=sum(x['k'] for x in rows),wall=time.monotonic()-start,cpu=time.process_time()-cpu,before=before,after=after,payload_bytes=payload_bytes,framing_cancel_bytes=control_bytes,states=[info(x) for x in sockets])),flush=True)
 except Exception as e:print(json.dumps(dict(ok=False,error=repr(e),traceback=traceback.format_exc(),before=before,after=counters(n),elapsed=time.monotonic()-t,rows=locals().get('rows',[]))),flush=True)
 finally:
  for s in sockets:
   try:s.sendall(struct.pack('!I',0));s.recv(1);s.close()
   except OSError:pass
def gateway():
 listener=socket.socket();listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);listener.bind(('0.0.0.0',9000));listener.listen();client=worker=None;n=0;print('GATEWAY_READY',flush=True)
 def close():
  nonlocal client,worker
  out={}
  if client is not None:
   try:
    client.stdin.write(json.dumps(dict(cmd='close'))+'\n');client.stdin.flush();client.wait(timeout=8)
   except Exception:client.kill();client.wait()
   out['client_exit']=client.returncode;client=None
  if worker is not None:
   try:worker.wait(timeout=8)
   except subprocess.TimeoutExpired:worker.kill();worker.wait()
   out['server_exit']=worker.returncode;worker=None
  return out
 while True:
  s,_=listener.accept()
  with s:
   try:
    r=recvj(s);tick=time.monotonic()
    if r['cmd']=='setup':
     close();o=setup(r['paths'])
     for name in ['mc','ms']:
      ns(name,'sysctl','-qw','net.mptcp.add_addr_timeout=1')
      for i in range(1,r['paths']+1):
       ns(name,'tc','qdisc','replace','dev',f'p{i}','root','netem','limit','1000','delay',str(r.get('delay_ms',.2))+'ms','rate',str(r.get('rate_mbit',32))+'mbit')
     o['setup_wall']=time.monotonic()-tick
    elif r['cmd']=='begin':
     close();C=r['C'];n=r['paths'];worker=subprocess.Popen(['ip','netns','exec','ms','python3','/guest_acquire.py','server',str(C+2)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
     for c in range(C):
      if not worker.stdout.readline().startswith('READY'):raise RuntimeError(worker.stderr.read())
     client=subprocess.Popen(['ip','netns','exec','mc','python3','/guest_acquire.py','child',str(n),str(C)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
     o=json.loads(client.stdout.readline());o['begin_wall']=time.monotonic()-tick
    elif r['cmd'] in ['get','snapshot','mission_start','mission_status','mission_policy','mission_finish']:
     client.stdin.write(json.dumps(r)+'\n');client.stdin.flush();o=json.loads(client.stdout.readline());o['request_wall']=time.monotonic()-tick
    elif r['cmd']=='end':
     o=close();time.sleep(.05);o['counters']=json.loads(ns('mc','python3','/guest_acquire.py','counters',str(n)));o['end_wall']=time.monotonic()-tick
    else:raise ValueError('unknown command')
    sendj(s,dict(ok=True,result=o))
   except Exception as e:close();sendj(s,dict(ok=False,error=repr(e),traceback=traceback.format_exc()))
if __name__=='__main__':
 if sys.argv[1]=='gateway':gateway()
 elif sys.argv[1]=='server':server(int(sys.argv[2]))
 elif sys.argv[1]=='child':child(int(sys.argv[2]),int(sys.argv[3]))
 elif sys.argv[1]=='counters':print(json.dumps(counters(int(sys.argv[2]))))

