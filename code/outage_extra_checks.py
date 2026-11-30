"""Input separation, independent gradient checks, endpoint censoring and tradeoff plots."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd,torch
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from outage_learning import ROOT,R,OUT,NAMES,IMAGES,data,Learner,clip
from outage_core import LABEL
LABEL['envelope']='Envelope audit'
report={'status':'PASS','gradients':{},'role_overlap':{}}
for name in NAMES:
 d,_=data(name,0);net=Learner(d,0,name in IMAGES);net.sync();x,y=d['X'][:19],d['y'][:19]
 if name not in IMAGES:
  v=torch.tensor(net.v,dtype=torch.float64,requires_grad=True);D,H,C=net.d,net.h,net.c;a=D*H;b=a+H;c=b+H*C
  W=v[:a].reshape(D,H);bias=v[a:b];V=v[b:c].reshape(H,C);out=v[c:]
  logits=torch.relu(torch.tensor(x,dtype=torch.float64)@W+bias)@V+out;loss=torch.nn.functional.cross_entropy(logits,torch.tensor(y));loss.backward();auto=clip(v.grad.detach().numpy());manual=net.grad(x,y);error=float(np.max(np.abs(auto-manual)));assert error<2e-6,(name,error);report['gradients'][name]={'maximum_clipped_gradient_error':error,'reference':'independent torch autograd float64'}
 else:
  # Cross-check directional derivative of the un-clipped loss, away from ReLU kinks.
  net.net.zero_grad(set_to_none=True);loss=torch.nn.functional.cross_entropy(net.logits(x),torch.from_numpy(y));loss.backward();g=torch.cat([p.grad.reshape(-1) for p in net.net.parameters()]).detach().numpy();rng=np.random.default_rng(814);u=rng.normal(size=len(net.v)).astype('float32');u/=np.linalg.norm(u);original=net.v.copy();eps=.002
  vals=[]
  for sign in [-1,1]:
   net.v=original+sign*eps*u;net.sync();vals.append(float(torch.nn.functional.cross_entropy(net.logits(x),torch.from_numpy(y)).detach()))
  fd=(vals[1]-vals[0])/(2*eps);exact=float(g@u);error=abs(fd-exact);assert error<.002,(name,error);report['gradients'][name]={'directional_error':error,'finite_difference':fd,'autograd_direction':exact,'tolerance':.002}
  roles={k:{hashlib.sha256(im.tobytes()).digest() for im in d[k]} for k in ['X','Xv','Xr','Xt']+(['Xu'] if name=='femnist' else [])};overlap=sum(len(v&roles[b]) for i,(a,v) in enumerate(roles.items()) for b in list(roles)[i+1:]);assert overlap==0;report['role_overlap'][name]=overlap
  if name=='femnist':
   assert set(d['test_writer']).isdisjoint(d['unseen_writer']);report['unseen_writer_disjoint']=True
 # Input identities used for development/root/train are distinct even if feature values coincide.
 ids=[set(d[k].tolist()) for k in ['train_ids','val_ids','root_ids']];assert not(ids[0]&ids[1] or ids[0]&ids[2] or ids[1]&ids[2])
df=pd.read_csv(R/'main.csv');rows=[]
for r in df.itertuples():
 cp=pd.read_csv(OUT/'checkpoints'/f'{r.key}.csv');idx=np.flatnonzero(cp.balanced_accuracy.to_numpy()>=r.target)
 if len(idx):
  j=idx[0];rows.append(dict(key=r.key,event=True,lower=float(cp.simulated_time.iloc[j-1]) if j else 0.,upper=float(cp.simulated_time.iloc[j]),first_checkpoint=int(cp['round'].iloc[j])))
 else:rows.append(dict(key=r.key,event=False,lower=float(cp.simulated_time.iloc[-1]),upper=None,first_checkpoint=None))
target_rows=pd.DataFrame(rows);target_rows['interpretation']='checkpoint detection bracket; does not identify unobserved first crossings';target_rows.to_csv(R/'target_censoring_intervals.csv',index=False)
plt.rcParams.update({'font.size':8,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,2,figsize=(8,3.4),layout='constrained');markers=['o','s','^','v','D','P','X','<','>','h','*','p'];order=['short','middle','long','reserve_all','reactive','count_only','empirical','independent','static_cert','certified','ipw','envelope']
for ax,name in zip(axes,['cifar10','femnist']):
 g=df[(df.dataset==name)&(df.regime=='shared_shocks')].groupby('method')[['balanced_accuracy','simulated_time','bytes','failure']].mean()
 for i,m in enumerate(order):
  r=g.loc[m];sc=ax.scatter(r.simulated_time,100*(1-r.balanced_accuracy),s=35+75*r.bytes/g.bytes.max(),c=[r.failure],vmin=0,vmax=.65,cmap='viridis',marker=markers[i],edgecolors='black',linewidths=.4)
  if m in ['short','envelope','reactive','reserve_all']:
   ax.annotate({'short':'Short','envelope':'Envelope','reactive':'Reactive','reserve_all':'All reserves'}[m],(r.simulated_time,100*(1-r.balanced_accuracy)),xytext=(3,5 if m!='reactive' else -11),textcoords='offset points',fontsize=6)
 ax.set_title('CIFAR-10' if name=='cifar10' else 'FEMNIST');ax.set_xlabel('Training deadline sum');ax.set_ylabel('Balanced error (%)');ax.margins(.15)
fig.colorbar(sc,ax=axes,label='Coverage-failure probability',shrink=.8);fig.savefig(ROOT/'figures/pareto.pdf');plt.close(fig)
(R/'extra_verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
ratios=[]
for metric in ['bytes','wasted_gradients','simulated_time']:
 z=df.pivot(index=['dataset','regime','seed'],columns='method',values=metric)
 for regime in ['shared_shocks','independent_groups']:ratios.append(dict(regime=regime,metric=metric,mean_paired_ratio=float((z.envelope/z.reactive).xs(regime,level='regime').mean()),comparison='envelope/reactive',caution='35 paired dataset/seed ratios; five network streams, not 35 independent network replications'))
pd.DataFrame(ratios).to_csv(R/'resource_tradeoff_ratios.csv',index=False)
