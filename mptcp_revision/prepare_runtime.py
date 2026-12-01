"""Download/extract Debian runtime packages without installing into the host."""
from pathlib import Path
import subprocess,json,hashlib
P=Path(__file__).resolve().parent;A=P/'runtime/apt';R=P/'runtime/root'
for d in [A/'lists/partial',A/'archives/partial',R]:d.mkdir(parents=True,exist_ok=True)
(A/'status').touch();(A/'sources.list').write_text('deb https://deb.debian.org/debian trixie main\n')
(A/'apt.conf').write_text(f'''Dir::Etc::sourcelist "{A}/sources.list";
Dir::Etc::sourceparts "-";
Dir::State::lists "{A}/lists";
Dir::State::status "{A}/status";
Dir::Cache::archives "{A}/archives";
Debug::NoLocking "true";
APT::Sandbox::User "{__import__('getpass').getuser()}";
''')
subprocess.run(['apt-get','-c',str(A/'apt.conf'),'update'],check=True)
subprocess.run(['apt-get','-c',str(A/'apt.conf'),'--download-only','--yes','--no-install-recommends','install','qemu-system-x86','linux-image-amd64','busybox-static','iproute2'],check=True)
packages=[]
for f in sorted((A/'archives').glob('*.deb')):
 subprocess.run(['dpkg-deb','-x',str(f),str(R)],check=True)
 packages.append(dict(file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
(P/'runtime/packages.json').write_text(json.dumps(packages,indent=2))
