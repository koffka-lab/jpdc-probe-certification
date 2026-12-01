from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
d=pd.read_csv(P/'outcomes.csv');rng=np.random.default_rng(920999);ix=rng.integers(0,40,(5000,40));rho=np.linspace(0,.10,101)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(6.6,3.8))
for comp,color,label in [('guard256','#2457a6','Guarded threshold'),('priced_marginal_pure','#b15c14','Priced marginal')]:
 def arr(mode,m):return d[(d['mode']==mode)&(d.quota==192)&(d.method==m)].sort_values('block').new_backup_MiB.to_numpy()
 jw,jr,cw,cr=arr('routine','joint'),arr('renewal','joint'),arr('routine',comp),arr('renewal',comp)
 vals=[];lo=[];hi=[]
 for x in rho:
  a=(1-x)*jw+x*jr;b=(1-x)*cw+x*cr
  vals.append(100*(1-a.mean()/b.mean()));z=100*(1-a[ix].mean(1)/b[ix].mean(1));lo.append(np.quantile(z,.025));hi.append(np.quantile(z,.975))
 ax.plot(rho*100,vals,color=color,label=label,lw=2);ax.fill_between(rho*100,lo,hi,color=color,alpha=.15)
ax.axhline(10,color='#555',ls='--',lw=1,label='10% interpretation threshold')
ax.set(xlabel='Fraction of requests requiring evidence renewal (%)',ylabel='Backup acquisition saving (%)',xlim=(0,10))
ax.legend(frameon=False,fontsize=9);ax.grid(axis='y',alpha=.2);fig.tight_layout()
fig.savefig(P/'renewal_sensitivity.pdf');fig.savefig(P/'renewal_sensitivity.png',dpi=180)
