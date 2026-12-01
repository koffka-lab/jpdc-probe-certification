"""Complete context/lifetime decision maps and blocked search timing summaries."""
import os
os.sched_setaffinity(0,{0})
from scalable_acquisition_v2 import OUT,ROOT
import numpy as np,pandas as pd,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
A=OUT/'analysis_v2';s=pd.read_csv(A/'summary.csv');df=pd.read_csv(A/'all_workflows.csv')
contexts=[2,8,32,128,256,512,1024,2048];horizons=[6000,120000,960000,15360000]
fig,axes=plt.subplots(1,3,figsize=(11.4,4.1),sharey=True)
for ax,method,label in zip(axes,['probe_variance','direct_variance','mdp_probe'],['Variance probe','Variance direct','MDP probe']):
 g=s[(s.environment=='favorable')&(s.method==method)].set_index(['C','L']);values=np.array([[g.loc[(C,L),'saving_percent'] for L in horizons] for C in contexts]);im=ax.imshow(values,aspect='auto',cmap='RdBu',vmin=-12,vmax=12)
 for i,C in enumerate(contexts):
  for j,L in enumerate(horizons):
   row=g.loc[(C,L)];ax.text(j,i,f"{int(row.replacements)}/{int(row.n)}",ha='center',va='center',fontsize=8,color='white' if abs(values[i,j])>7 else 'black')
 ax.set_title(label,fontsize=10);ax.set_xticks(range(4),['6k','120k','960k','15.36m']);ax.set_xlabel('Remaining deployment rounds');ax.set_yticks(range(8),contexts)
axes[0].set_ylabel('Contexts');fig.subplots_adjust(left=.07,right=.88,bottom=.15,top=.88,wspace=.12);bar=fig.colorbar(im,cax=fig.add_axes([.9,.16,.018,.7]));bar.set_label('Total saving versus reactive (%)');fig.savefig(ROOT/'figures/scaling_v2_boundary.pdf',bbox_inches='tight');fig.savefig(ROOT/'figures/scaling_v2_boundary.png',dpi=160,bbox_inches='tight');plt.close(fig)
bench=pd.read_csv(A/'search_benchmark.csv');rng=np.random.default_rng(45002);rows=[]
for C,g in bench.groupby('C'):
 x=g.pivot(index='block',columns=['kind','direct'],values='seconds').to_numpy();boot=np.median(x[rng.integers(0,len(x),(10000,len(x)))],axis=(1,2));rows.append(dict(C=int(C),states=len(x),timings=x.size,median_seconds=float(np.median(x)),bootstrap95_lo=float(np.quantile(boot,.025)),bootstrap95_hi=float(np.quantile(boot,.975)),maximum_iterations=int(g.iterations.max()),maximum_relative_gap=float(g.relative_gap.max()),score_array_bytes=int(g.score_array_bytes.max())))
pd.DataFrame(rows).to_csv(A/'search_summary.csv',index=False)
# All physical lifetimes are assumed; these are retrospective expected break-even diagnostics.
breaks=[]
for (e,C,L,method),g in df.groupby(['environment','C','L','method']):
 gain=(g.success*g.true_gain).mean();breaks.append(dict(environment=e,C=int(C),L=int(L),method=method,mean_additional=g.additional.mean(),mean_success_weighted_gain=gain,expected_break_even=g.additional.mean()/gain if gain else float('inf')))
pd.DataFrame(breaks).to_csv(A/'expected_break_even.csv',index=False)
print(pd.DataFrame(rows).tail(3).to_string(index=False))

# Descriptive evidence-expiry sensitivity: hold longest-horizon acquisition fixed.
from scipy.stats import t
expiry=[]
base=df[(df.environment=='favorable')&(df.L==15360000)]
for (C,method),g in base.groupby(['C','method']):
 for usable in [6000,120000,960000,15360000]:
  x=g.additional-g.reactive_additional-usable*g.success*g.true_gain
  se=x.std(ddof=1)/len(x)**.5;delta=t.ppf(.975,len(x)-1)*se
  expiry.append(dict(C=int(C),method=method,declared_L=15360000,actual_usable=usable,n=len(g),mean_excess=x.mean(),lo=x.mean()-delta,hi=x.mean()+delta,interpretation='Retrospective expected-cost sensitivity, acquisition held fixed; compatible law assumed.'))
pd.DataFrame(expiry).to_csv(A/'expiry_sensitivity.csv',index=False)
