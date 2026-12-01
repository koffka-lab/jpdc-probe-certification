"""Build an isolated MPTCP-capable guest from locally extracted Debian packages."""
from pathlib import Path
import shutil,subprocess,os,gzip
P=Path(__file__).resolve().parent; R=P/'runtime/root'; G=P/'runtime/guest'
G.mkdir(parents=True,exist_ok=True)
def cp(src,dst=None):
 src=Path(src);dst=G/str(dst or src).lstrip('/');dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
def binary(src,dst):
 cp(src,dst)
 for line in subprocess.check_output(['ldd',str(src)],text=True,stderr=subprocess.STDOUT).splitlines():
  for item in line.split():
   if item.startswith('/') and Path(item).is_file():cp(item)
for d in ['proc','sys','dev','tmp','run','run/netns','etc','bin','sbin','usr/bin','lib/modules']: (G/d).mkdir(parents=True,exist_ok=True)
busy=R/'usr/bin/busybox';cp(busy,'/bin/busybox')
for name in ['sh','mount','umount','mkdir','modprobe','ip','sleep','poweroff','cat','echo','ln','sysctl']:
 d=G/'bin'/name
 if not d.exists():d.symlink_to('busybox')
binary('/usr/bin/python3.13','/usr/bin/python3')
shutil.copytree('/usr/lib/python3.13',G/'usr/lib/python3.13',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','test','tests'))
for so in (G/'usr/lib/python3.13/lib-dynload').glob('*.so'):
 for line in subprocess.check_output(['ldd',str(so)],text=True,stderr=subprocess.DEVNULL).splitlines():
  for item in line.split():
   if item.startswith('/') and Path(item).is_file():cp(item)
for name in ['ip','tc','ss']:binary(shutil.which(name),'/sbin/'+name)
version=next((R/'usr/lib/modules').iterdir()).name
modroot=R/'usr/lib/modules'/version
if not (modroot/'modules.dep').exists():
 subprocess.run([str(R/'usr/sbin/depmod'),'-b',str(R),'-m','usr/lib/modules',version],env=dict(os.environ,LD_LIBRARY_PATH=str(R/'usr/lib/x86_64-linux-gnu')),check=True)
deps={}
for line in (modroot/'modules.dep').read_text().splitlines():
 a,b=line.split(':',1);deps[a]=b.split()
selected=set()
def add(k):
 if k in selected:return
 selected.add(k)
 for child in deps[k]:add(child)
for name in ['veth','sch_netem','e1000']:
 for k in deps:
  if Path(k).name.split('.')[0]==name:add(k)
for k in selected:cp(modroot/k,'/lib/modules/'+version+'/'+k)
for name in ['modules.dep','modules.alias','modules.builtin','modules.order','modules.softdep']:
 if (modroot/name).exists():cp(modroot/name,'/lib/modules/'+version+'/'+name)
cp(P/'guest_agent.py','/guest_agent.py')
(G/'init').write_text('''#!/bin/sh
export PATH=/sbin:/usr/bin:/bin
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mkdir -p /dev/pts /run/netns
mount -t devpts devpts /dev/pts
modprobe e1000
modprobe veth
modprobe sch_netem
ip link set lo up
ip link set eth0 up
ip addr add 10.0.2.15/24 dev eth0
ip route add default via 10.0.2.2
echo MPTCP_GUEST_READY
exec python3 /guest_agent.py gateway
''');(G/'init').chmod(0o755)
# Write newc ourselves: no host cpio installation or privileged device nodes needed.
buf=bytearray();ino=1
def entry(name,data,mode):
 global ino
 nb=name.encode()+b'\0';fields=[ino,mode,0,0,1,0,len(data),0,0,0,0,len(nb),0];ino+=1
 buf.extend(b'070701'+b''.join(f'{v:08x}'.encode() for v in fields));buf.extend(nb)
 buf.extend(b'\0'*((-len(buf))%4));buf.extend(data);buf.extend(b'\0'*((-len(buf))%4))
for f in sorted(G.rglob('*')):
 st=f.lstat();data=os.readlink(f).encode() if f.is_symlink() else f.read_bytes() if f.is_file() else b''
 entry(str(f.relative_to(G)),data,st.st_mode)
entry('TRAILER!!!',b'',0)
(P/'runtime/initramfs.cpio.gz').write_bytes(gzip.compress(bytes(buf),compresslevel=3))
print({'kernel':version,'modules':len(selected),'initramfs_bytes':(P/'runtime/initramfs.cpio.gz').stat().st_size})
