from pathlib import Path
import subprocess,os,json,time,sys
P=Path(__file__).resolve().parent;OLD=P.parent/'mptcp_revision';R=OLD/'runtime/root'
args=[str(R/'usr/bin/qemu-system-x86_64'),'-L',str(R/'usr/share/qemu'),'-bios',str(R/'usr/share/seabios/bios-256k.bin'),'-machine','pc,accel=tcg','-m','768','-smp','2','-nographic','-vga','none','-no-reboot','-kernel',str(next((R/'boot').glob('vmlinuz-*'))),'-initrd',str(P/'runtime/initramfs.cpio.gz'),'-append','console=ttyS0 rdinit=/init panic=-1 quiet','-netdev','user,id=mgmt,hostfwd=tcp:127.0.0.1:19090-:9000','-device','e1000,netdev=mgmt,romfile=','-monitor','none']
with open(P/'runtime/guest.log','w') as f:p=subprocess.Popen(args,env=dict(os.environ,LD_LIBRARY_PATH=str(R/'usr/lib/x86_64-linux-gnu')),stdout=f,stderr=subprocess.STDOUT)
try:
 for i in range(160):
  if p.poll() is not None:raise RuntimeError('Guest exited')
  if 'GATEWAY_READY' in (P/'runtime/guest.log').read_text(errors='replace'):break
  time.sleep(.25)
 else:raise RuntimeError('Guest not ready')
 subprocess.run([sys.executable,str(P/sys.argv[1])]+sys.argv[2:],check=True)
finally:
 p.terminate()
 try:p.wait(timeout=5)
 except subprocess.TimeoutExpired:p.kill();p.wait()

