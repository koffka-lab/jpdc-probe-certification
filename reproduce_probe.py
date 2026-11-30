"""Reproduce current probe analysis or regenerate in an isolated new directory."""
from pathlib import Path
import argparse,shutil,subprocess,sys,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['analysis','full'],default='analysis');p.add_argument('--destination',required=True);p.add_argument('--physical',action='store_true');p.add_argument('--tcp-variants',action='store_true');a=p.parse_args();src=Path(__file__).resolve().parent;dst=Path(a.destination).resolve()
if dst.exists():raise SystemExit('Choose a new destination; existing evidence must not be overwritten.')
freeze=json.loads((src/'PROBE_FREEZE.json').read_text())
for name,digest in freeze['sha256'].items():assert hashlib.sha256((src/name).read_bytes()).hexdigest()==digest,name
dst.mkdir(parents=True);shutil.copytree(src/'code',dst/'code');shutil.copytree(src/'manuscript',dst/'manuscript');(dst/'figures').mkdir();(dst/'results').mkdir()
def run(script,*args):subprocess.run([sys.executable,str(dst/'code'/script),*map(str,args)],check=True)
if a.mode=='analysis':shutil.copytree(src/'results/audit_design',dst/'results/audit_design')
else:
 run('audit_design.py','--split','confirmation_reuse','--start',7000,'--count',60,'--prior-rows',6000)
 run('audit_design.py','--split','confirmation_cold','--start',7200,'--count',60)
 run('audit_target.py','--split','confirmation_target','--start',7400,'--count',120,'--cases','shared','--targets',.2,'--horizon',120000)
 run('audit_target.py','--split','confirmation_target_stress','--start',7400,'--count',120,'--cases','shared','--targets',.15,.25)
for script in ['probe_analysis.py','probe_tradeoffs.py','probe_math_audit.py','probe_validate.py']:run(script)
if a.physical or a.tcp_variants:shutil.copytree(src/'data/expanded',dst/'data/expanded')
if a.physical:run('probe_tcp.py');run('probe_physical_report.py')
if a.tcp_variants:run('probe_tcp_variants.py');run('probe_transport_report.py')
run('probe_computation.py')
print('Completed',a.mode,'reproduction in',dst)
