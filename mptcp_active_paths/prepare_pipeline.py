"""Create a development-only pipelined transport from the frozen paced sender.

The primary acquisition study is never modified. Pipelining is needed to test
active payload use of multiple subflows, rather than merely establishing them.
"""
from pathlib import Path
P=Path(__file__).resolve().parent
src=(P.parent/'mptcp_acquisition/guest_acquire.py').read_text()
helper='''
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

'''
src=src.replace('def child(n,C):',helper+'def child(n,C):')
first=src.index('    for part in range(count):',src.index('def child(n,C):'))
last=src.index('    complete=sent==count;',first)
src=src[:first]+"    sent,acks,last=transmit_window(s,count,jobid,index,tick,deadline,r.get('window',32))\n"+src[last:]
(P/'guest_acquire.py').write_text(src)
t=(P/'transport.py').read_text();t=t.replace("stream=stream,couple_actions=couple_actions)","stream=stream,couple_actions=couple_actions,window=self.e.get('window',32))")
(P/'transport.py').write_text(t)
print('Prepared pipelined development sender; primary frozen sources unchanged')
