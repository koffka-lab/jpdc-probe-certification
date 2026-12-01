"""Frozen contrasts and transparent secondary summaries of every acquisition outcome."""
import os
os.sched_setaffinity(0,{0})
from scalable_acquisition import *
import pandas as pd
import gzip
from scipy.stats import t,beta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
A=OUT/'analysis_2048';A.mkdir(exist_ok=True)
rows=[]
for path in sorted((OUT/'confirmation_2048').glob('*.json.gz')):
 d=json.loads(gzip.decompress(path.read_bytes()));rows.append({k:v for k,v in d.items() if k not in ['trace','records','env','method_order']})
df=pd.DataFrame(rows);assert len(df)==10080;old=pd.read_csv(OUT/'analysis/all_workflows.csv');df=pd.concat([old[df.columns],df],ignore_index=True);assert len(df)==15360;df['acquisition']=df.baseline+df.optional+df.controller_seconds/UNIT;df['additional']=df.optional+df.controller_seconds/UNIT
keys=['environment','C','L','seed'];react=df[df.method=='reactive'][keys+['total','additional']].rename(columns={'total':'reactive_total','additional':'reactive_additional'})
df=df.merge(react,on=keys,validate='many_to_one');df['saving']=df.reactive_total-df.total;df['saving_percent']=100*df.saving/df.reactive_total;df.to_csv(A/'all_workflows.csv',index=False)
summary=[]
for key,g in df.groupby(['environment','C','L','method']):
 d=dict(zip(['environment','C','L','method'],key));d.update(n=len(g),admitted=int(g.admitted.sum()),replacements=int(g.success.sum()))
 for col in ['baseline','optional','controller_seconds','source_search_seconds','mdp_seconds','mdp_calls','additional','acquisition','saving','saving_percent','total']:
  x=g[col].to_numpy();d[col]=x.mean();se=x.std(ddof=1)/len(x)**.5;d[col+'_lo']=x.mean()-t.ppf(.975,len(x)-1)*se;d[col+'_hi']=x.mean()+t.ppf(.975,len(x)-1)*se
 s=int(g.success.sum());d['success_lower_primary']=float(beta.ppf(.05/40,s,len(g)-s+1)) if s else 0
 summary.append(d)
su=pd.DataFrame(summary);su.to_csv(A/'summary.csv',index=False)
primary=df[(df.environment=='favorable')&(df.L==15360000)];contrasts=[];rng=np.random.default_rng(41001)
for C in [2,8,32,128,256,512,1024,2048]:
 for first,second in [('mdp_probe','mdp_direct'),('probe_variance','direct_variance'),('mdp_probe','probe_variance')]:
  a=primary[(primary.C==C)&(primary.method==first)].set_index('seed');b=primary[(primary.C==C)&(primary.method==second)].set_index('seed');assert a.index.equals(b.index)
  for col in ['additional','total','success']:
   x=a[col].astype(float).to_numpy()-b[col].astype(float).to_numpy();se=x.std(ddof=1)/len(x)**.5;critical=t.ppf(1-.05/48,len(x)-1);boot=x[rng.integers(0,len(x),(10000,len(x)))].mean(1)
   contrasts.append(dict(C=C,first=first,second=second,metric=col,n=len(x),mean=x.mean(),adjusted_lo=x.mean()-critical*se,adjusted_hi=x.mean()+critical*se,bootstrap95_lo=np.quantile(boot,.025),bootstrap95_hi=np.quantile(boot,.975)))
pd.DataFrame(contrasts).to_csv(A/'primary_contrasts.csv',index=False)
df.groupby(['environment','C','L','method','reason']).size().rename('count').reset_index().to_csv(A/'terminal_reasons.csv',index=False)
labels={'mdp_probe':'MDP probe','mdp_direct':'MDP direct','probe_variance':'Variance probe','direct_variance':'Variance direct','target':'Target direct'}
fig,ax=plt.subplots(1,3,figsize=(12,3.4));colors=['#1565c0','#c62828','#00897b','#ef6c00','#6a1b9a']
for (method,label),color in zip(labels.items(),colors):
 g=su[(su.environment=='favorable')&(su.L==15360000)&(su.method==method)].sort_values('C')
 ax[0].plot(g.C,g.additional,'o-',label=label,color=color);ax[1].plot(g.C,g.replacements/g.n,'o-',color=color);ax[2].plot(g.C,g.saving_percent,'o-',color=color)
for a in ax:a.set_xscale('log',base=2);a.set_xticks([2,8,32,128,512,2048],[2,8,32,128,512,2048]);a.set_xlabel('Contexts');a.grid(alpha=.2)
ax[0].set_yscale('log');ax[0].set_ylabel('Additional acquisition cost');ax[1].set_ylabel('Replacement proportion');ax[1].set_ylim(-.02,1.05);ax[2].set_ylabel('Total savings versus reactive (%)');ax[2].axhline(0,color='black',lw=.7)
fig.legend(loc='lower center',ncol=5,frameon=False,bbox_to_anchor=(.5,-.02));fig.tight_layout(rect=[0,.12,1,1]);fig.savefig(ROOT/'figures/scaling_2048_primary.pdf',bbox_inches='tight');fig.savefig(ROOT/'figures/scaling_2048_primary.png',dpi=160,bbox_inches='tight');plt.close(fig)
print(su[(su.environment=='favorable')&(su.L==15360000)][['C','method','replacements','optional','controller_seconds','additional','saving','saving_percent']].to_string(index=False))
print(pd.DataFrame(contrasts).query("metric=='total'").to_string(index=False))
