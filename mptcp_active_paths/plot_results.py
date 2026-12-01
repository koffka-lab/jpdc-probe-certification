from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent;d=pd.read_csv(P/'contrasts.csv')
plt.rcParams.update({'font.size':8,'xtick.labelsize':7,'ytick.labelsize':8})
fig,axs=plt.subplots(1,3,figsize=(6.4,2.6),sharey=True)
for ax,(metric,title,unit,scale) in zip(axs,[('acquisition_wall','Audit time','s',1),('secondary_acquisition_bytes','Secondary traffic','MiB',2**20),('complete_job_wall','Total job time','s',1)]):
 for i,control in enumerate(['guard256','priced_marginal_pure']):
  r=d[(d.quota==96)&(d.control==control)&(d.metric==metric)].iloc[0]
  ax.errorbar(r.mean_difference/scale,i,xerr=[[(r.mean_difference-r.lo)/scale],[(r.hi-r.mean_difference)/scale]],fmt='o',color='#245c8c',capsize=3)
 ax.axvline(0,color='#777',lw=.8,ls='--');ax.set_title(title,fontsize=9);ax.set_xlabel('Difference ('+unit+')');ax.grid(axis='x',alpha=.2);ax.spines[['top','right']].set_visible(False)
axs[0].set_yticks([0,1],['Guarded','Marginal']);axs[0].invert_yaxis()
fig.suptitle('Four active MPTCP paths: joint minus control',fontsize=10)
fig.text(.5,.01,'40 paired contracts; constrained allowance; adjusted 95% intervals.',ha='center',fontsize=8)
fig.tight_layout(rect=(0,.075,1,.91));fig.savefig(P/'measured_contrasts.pdf');fig.savefig(P/'measured_contrasts.png',dpi=200);plt.close(fig)
