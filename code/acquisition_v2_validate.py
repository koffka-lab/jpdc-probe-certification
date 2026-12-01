"""Independent replay of every saved observation, launch guard and final gate."""
from pathlib import Path
import json,hashlib,sys,numpy as np,pandas as pd
from acquisition_v2 import OUT,ROOT
from audit_design import cs,COVERED
from probe_validate import scalar

def main(physical=False):
 count=checks=roots=repairs=0;groups={};bad_selected=0
 paths=sorted((OUT/'contention').glob('audit_*.json')) if physical else [p for s in ['matched','resolution','domain'] for p in sorted((OUT/s).glob('*.json'))]
 for path in paths:
  d=json.loads(path.read_text());z=dict(np.load(path.with_suffix('.npz')));N=len(z['y']);assert N%100==0;n=np.zeros(6,int);k=n.copy();ns=[];ks=[]
  missing=z.get('missing',None)
  if missing is None:missing=~COVERED[z['h']]
  for j in range(0,N,100):
   for c in range(2):
    ix=z['c'][j:j+100]==c;n[4+c]+=ix.sum();k[4+c]+=missing[j:j+100][ix].sum()
    for a in range(2):
     ii=ix&(z['macro'][j:j+100]==a);n[2*c+a]+=ii.sum();k[2*c+a]+=z['y'][j:j+100][ii].sum()
   ns.append(n.copy());ks.append(k.copy())
  ns=np.array(ns);ks=np.array(ks);lo,up=cs(ns,ks);lo=np.maximum.accumulate(lo,axis=0);up=np.minimum.accumulate(up,axis=0);paid=np.cumsum(z['cost'].reshape(-1,100).sum(1));bn=d['prior']//100-1
  assert abs(paid[-1]-d['paid'])<1e-7 and abs(paid[bn]-d['base'])<1e-7
  assert bool(max(up[bn,[0,2]])<=.15)==d['admitted'];assert d['optional']<=min(.2*d['L'],20000)+1e-7
  key=(path.parent.name,d['seed'],d.get('environment',d.get('condition')),d['prior']);dig=hashlib.sha256(b''.join(z[k][:d['prior']].tobytes() for k in ['c','macro','y','cost'])).hexdigest()
  if key in groups:assert groups[key]==dig
  else:groups[key]=dig
  for row in d['trace']:
   j=sum(row['n'][4:])//100-1;assert np.array_equal(row['n'],ns[j]) and np.array_equal(row['k'],ks[j]);assert np.allclose(row['lo'],lo[j],atol=1e-10) and np.allclose(row['up'],up[j],atol=1e-10);assert abs(row['paid']-paid[j])<1e-7;checks+=1
   if 'source' in row:
    u=np.array(row['source']);assert min(u)>=0 and max(u)<=1;assert paid[j]-d['base']+100*max(d['costs'])<=min(.2*d['L'],20000)+1e-7
    if d['method']=='direct':assert max((1-u)*lo[j,[0,2]]+u*lo[j,[1,3]])<=.15+1e-10
    if d['method']=='repair':
     floor=(1-d['target'])*up[j,[0,2]]+d['target']*lo[j,[1,3]]>.15;assert np.array_equal(floor,row['ceiling_repair']);assert np.all(u[floor]==0);repairs+=int(floor.any())
  if count%101==0:
   for i in range(6):
    a,b=scalar(ns[-1,i],ks[-1,i]);l,u=cs(ns[-1,i],ks[-1,i]);assert abs(a-l)<1e-8 and abs(b-u)<1e-8;roots+=1
  if d['success']:
   a=d['target'];risk=(1-a)*up[-1,[0,2]]+a*up[-1,[1,3]]
   if d['method']=='target':
    for c in range(2):
     ix=z['c'][d['prior']:]==c;fn=ix.sum();fk=z['y'][d['prior']:][ix].sum();risk[c]=min(risk[c],scalar(fn,fk,.005)[1])
   assert max(risk)<=.15+1e-9
   gain=a*(d['costs'][0]-d['costs'][1])*np.array(d['weights'])@lo[-1,4:]
   if d['method']!='variance_ungated':assert d['L']*gain>=d['optional']+d['cpu']/.002-1e-7
   if not physical:bad_selected+=int(d['target_true_risk']>.15)
  count+=1
  if count%1000==0:print('validated',count,flush=True)
 physical_records={}
 if physical:
  completed=sorted((OUT/'contention').glob('11*_*.json'));assert len(completed)==24 and count==72;deployment_rounds=0
  pairs=set()
  for path in completed:
   d=json.loads(path.read_text());pairs.add((d['seed'],d['condition']));key=hashlib.sha256(json.dumps(d['config'],sort_keys=True).encode()).hexdigest();assert key==d['configuration_key'];base=json.loads((path.parent/f"baseline_{d['seed']}_{d['condition']}.json").read_text());assert base['configuration_key']==key and len(base['rows'])==6000
   for method in d['methods']:
    q=path.parent/f"audit_{d['seed']}_{d['condition']}_{method['method']}";a=json.loads(q.with_suffix('.json').read_text());f=pd.read_csv(q.with_suffix('.csv'));z=np.load(q.with_suffix('.npz'));assert len(f)==len(z['y']) and a['configuration_key']==key
    assert np.array_equal(f.c.to_numpy(),z['c']) and np.array_equal(f.macro.to_numpy(),z['macro'])
    assert np.array_equal(f.failure.to_numpy(),z['y']) and np.array_equal(f.history.to_numpy(),z['h']) and np.allclose(f.deadline.to_numpy(),z['cost'])
    assert int((f.bytes_down+f.bytes_up).sum())==a['bytes'];assert abs(f.worker_cpu.sum()-a['worker_cpu'])<1e-6
    assert (f[['total_seconds','reset_seconds','worker_cpu']].to_numpy()>=0).all()
   for method,v in d['deployments'].items():
    f=pd.read_csv(path.parent/f"deploy_{d['seed']}_{d['condition']}_{method}.csv");assert len(f)==600 and int(f.failure.sum())==v['failures'];assert abs(f.total_seconds.mean()-v['mean_seconds'])<1e-10;assert abs(f.loop_wall_total.iloc[0]-v['loop_wall'])<1e-8;assert v['loop_wall']>=f.total_seconds.sum();deployment_rounds+=len(f)
  assert pairs=={(seed,c) for seed in range(11000,11012) for c in ['idle','busy']};physical_records=dict(completed_conditions=24,baseline_rounds=144000,deployment_rounds=deployment_rounds,raw_csv_npz_agreement=True,configuration_hashes=True)
 freeze=json.loads((ROOT/'REVISION2_FREEZE.json').read_text());assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in freeze['sha256'].items())
 r=dict(files=count,checkpoints=checks,scalar_roots=roots,baseline_groups=len(groups),verified_repair_batches=repairs,simulator_excess_risk_selections=None if physical else bad_selected,freeze_unchanged=True,status='PASS',physical_nominal=physical,physical_records=physical_records)
 (OUT/'analysis').mkdir(exist_ok=True);(OUT/'analysis'/('physical_validation.json' if physical else 'validation.json')).write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
if __name__=='__main__':main('--physical' in sys.argv)
