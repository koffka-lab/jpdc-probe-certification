"""Open-loop service sharing the audit paths; queues live for the whole mission."""
import socket,struct,time,threading,queue,random,hashlib,json,subprocess
from guest_agent import exact,info,counters
from guest_acquire import transmit_window,FRAME

class Mission:
 def __init__(self,r):
  self.r=r;self.sockets=[];self.rows=[];self.samples=[];self.events=[]
  self.stop_event=threading.Event();self.policy={};self.queues=[queue.Queue() for _ in range(r['C'])]
  self.errors=[];self.started=time.monotonic()
  for c in range(r['C']):
   s=socket.socket(socket.AF_INET,socket.SOCK_STREAM,262);s.settimeout(8)
   s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);s.connect(('10.77.1.2',32000+r['C']+c))
   until=time.monotonic()+8
   while True:
    x=info(s)
    if x['fallback']:raise RuntimeError('service TCP fallback')
    if x['subflows']==r['paths']:break
    if time.monotonic()>until:raise RuntimeError('service subflow negotiation')
    time.sleep(.01)
   self.sockets.append(s)
  self.origin=time.monotonic();self.before=counters(r['paths'])
  self.threads=[threading.Thread(target=self.worker,args=(c,),daemon=True) for c in range(r['C'])]
  self.producer=threading.Thread(target=self.arrivals,daemon=True)
  self.sampler=threading.Thread(target=self.sample,daemon=True)
  for t in self.threads+[self.producer,self.sampler]:t.start()
 def arrivals(self):
  r=self.r;idx=0
  while idx*r['arrival_interval']<r['duration']:
   scheduled=idx*r['arrival_interval'];time.sleep(max(0,self.origin+scheduled-time.monotonic()))
   c=idx%r['C'];u=random.Random(f"service:{r['seed']}:{idx}").random()
   count=r['sizes'][0] if u<r['mix'][c][0] else r['sizes'][1] if u<sum(r['mix'][c][:2]) else r['sizes'][2]
   self.queues[c].put(dict(index=idx,c=c,scheduled=scheduled,chunks=count,epoch=int(scheduled//r['epoch_seconds'])))
   idx+=1
  for q in self.queues:q.put(None)
 def worker(self,c):
  r=self.r;s=self.sockets[c]
  while True:
   row=self.queues[c].get()
   if row is None:break
   begin=time.monotonic()-self.origin;epoch=row['epoch'];choice=random.Random(f"policy:{r['seed']}:{row['index']}").random()
   # Evidence expires on the common wall-clock epoch boundary, even if a caller is delayed.
   current_epoch=int(begin//r['epoch_seconds'])
   qualified=self.policy.get(epoch,False) and current_epoch==epoch
   action=int(qualified and choice<r['target']);deadline=r['unit']*r['costs'][c][action]
   row.update(start=begin,action=action,qualified=qualified,deadline=deadline,queue_delay=begin-row['scheduled'],sent=0,acks=0,payload_bytes=0,delivered_bytes=0,framing_cancel_bytes=0)
   remaining=deadline-(begin-row['scheduled']);tick=time.monotonic()
   try:
    if remaining<=0:row.update(complete=False,k=1,expired_before_send=True)
    else:
     sent,acks,last=transmit_window(s,row['chunks'],row['index'],row['index'],tick,remaining,r['window'])
     complete=sent==row['chunks'];cancelbytes=0
     if not complete:
      b=struct.pack('!IIII',row['index'],0,row['chunks'],2);s.sendall(struct.pack('!I',len(b))+b)
      if exact(s,32)!=hashlib.sha256(b).digest():raise RuntimeError('service cancellation digest')
      cancelbytes=4+len(b)
     finish=(tick-self.origin)+last
     row.update(sent=sent,acks=acks,payload_bytes=sent*FRAME,framing_cancel_bytes=sent*4+cancelbytes,delivered_bytes=row['chunks']*FRAME if complete else 0,complete=complete,k=int(not complete or finish>row['scheduled']+deadline),ack_time=finish,expired_before_send=False)
   except Exception as e:
    row.update(complete=False,k=1,error=repr(e));self.errors.append(repr(e))
   row['end']=time.monotonic()-self.origin;self.rows.append(row)
 def sample(self):
  while not self.stop_event.is_set():
   tick=time.monotonic()-self.origin
   result=subprocess.run(['tc','-s','-j','qdisc','show'],capture_output=True,text=True)
   try:qd=json.loads(result.stdout)
   except Exception:qd=[]
   self.samples.append(dict(time=tick,application_queues=[q.qsize() for q in self.queues],qdisc=qd,counters=counters(self.r['paths'])))
   self.stop_event.wait(.25)
 def status(self):
  return dict(elapsed=time.monotonic()-self.origin,completed=len(self.rows),queued=[q.qsize() for q in self.queues])
 def set_policy(self,epoch,success):
  self.policy[int(epoch)]=bool(success);self.events.append(dict(time=time.monotonic()-self.origin,epoch=epoch,success=bool(success)))
  return self.status()
 def close(self):
  self.producer.join(timeout=self.r['duration']+10)
  for t in self.threads:t.join(timeout=12)
  self.stop_event.set();self.sampler.join(timeout=3)
  if self.producer.is_alive() or any(t.is_alive() for t in self.threads):raise RuntimeError('service mission failed to drain')
  after=counters(self.r['paths']);states=[info(s) for s in self.sockets]
  for s in self.sockets:s.sendall(struct.pack('!I',0));s.close()
  return dict(rows=sorted(self.rows,key=lambda x:x['index']),samples=self.samples,events=self.events,before=self.before,after=after,states=states,elapsed=time.monotonic()-self.origin,startup=self.origin-self.started,errors=self.errors)
