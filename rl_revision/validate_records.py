from pathlib import Path
import sys,json,gzip,numpy as np
from prototype import v
p=Path('rl_revision');checks=0;episodes=0;checkpoints=0
for f in sorted((p/'confirmation').glob('*.gz')):
 d=json.loads(gzip.decompress(f.read_bytes()));arr=np.array(d['records']);n=np.cumsum(arr[:,0],0);j=np.cumsum(arr[:,1],0);k=np.cumsum(arr[:,2],0);C=d['C'];cost=np.array(d['e']['costs']);w=np.array(d['e']['weights']);a=.2
 assert np.all((0<=k)&(k<=j)&(j<=n))
 lo,up=v.confidence(np.concatenate([n,n.sum(-1,keepdims=True)],-1),np.concatenate([k,j.sum(-1,keepdims=True)],-1),.04/(3*C));lo=np.maximum.accumulate(lo,0);up=np.minimum.accumulate(up,0)
 risk=(1-a)*up[-1,:,0]+a*up[-1,:,1];gl=a*np.sum(w*(cost[:,0]-cost[:,1])*lo[-1,:,2]);paid=np.sum(n[-1]+j[-1]*(cost-1));baseline=np.sum(n[0]+j[0]*(cost-1))
 assert np.isclose(paid-baseline,d['opt']) and np.isclose(baseline,d['base']);assert np.isclose(gl,d['gain_lower'])
 if d['success']:assert risk.max()<=.15+1e-12 and d['L']*gl+1e-7>=d['opt']+d['cpu']/.002
 assert (up[0,:,0].max()<=.15)==d['admitted'];assert d['opt']<=.2*d['L']+1e-7
 checks+=1;episodes+=int(n[-1].sum());checkpoints+=len(n)
report=dict(status='PASS',contracts=checks,acquired_observations=episodes,checkpoints=checkpoints,checks=['count consistency','cost ledger','running confidence intersections','baseline admission','final risk and repayment','nominal budget cap'])
(p/'record_validation.json').write_text(json.dumps(report,indent=2));print(report)
