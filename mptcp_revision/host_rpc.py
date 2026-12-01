import socket,struct,json
def request(obj,timeout=90):
 def read(s,n):
  b=bytearray()
  while len(b)<n:
   x=s.recv(n-len(b))
   if not x:raise EOFError('guest closed connection')
   b.extend(x)
  return bytes(b)
 with socket.create_connection(('127.0.0.1',19090),timeout=timeout) as s:
  b=json.dumps(obj).encode();s.sendall(struct.pack('!I',len(b))+b)
  r=json.loads(read(s,struct.unpack('!I',read(s,4))[0]))
  if not r['ok']:raise RuntimeError(json.dumps(r))
  return r['result']
if __name__=='__main__':
 import sys
 print(json.dumps(request(json.loads(sys.argv[1])),indent=2))
