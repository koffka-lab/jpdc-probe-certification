from pathlib import Path
import runpy,shutil,gzip,os
P=Path(__file__).resolve().parent;OLD=P.parent/'mptcp_revision';G=OLD/'runtime/guest';R=P/'runtime';R.mkdir(exist_ok=True)
if not G.exists():runpy.run_path(str(OLD/'build_guest.py'),run_name='__main__')
shutil.copy2(P/'guest_acquire.py',G/'guest_acquire.py')
shutil.copy2(P/'mission.py',G/'mission.py')
s=(G/'init').read_text().replace('/guest_agent.py gateway','/guest_acquire.py gateway');(G/'init').write_text(s)
buf=bytearray();ino=1
def entry(name,data,mode):
 global ino
 nb=name.encode()+b'\0';fields=[ino,mode,0,0,1,0,len(data),0,0,0,0,len(nb),0];ino+=1
 buf.extend(b'070701'+b''.join(f'{v:08x}'.encode() for v in fields));buf.extend(nb);buf.extend(b'\0'*((-len(buf))%4));buf.extend(data);buf.extend(b'\0'*((-len(buf))%4))
for f in sorted(G.rglob('*')):
 st=f.lstat();data=os.readlink(f).encode() if f.is_symlink() else f.read_bytes() if f.is_file() else b'';entry(str(f.relative_to(G)),data,st.st_mode)
entry('TRAILER!!!',b'',0);(R/'initramfs.cpio.gz').write_bytes(gzip.compress(bytes(buf),compresslevel=3,mtime=0))
print('Built acquisition guest',len(buf))

