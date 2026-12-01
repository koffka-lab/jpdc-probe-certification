"""Retained-method manuscript analysis; frozen observations and protections unchanged."""
from pathlib import Path
import pandas as pd,numpy as np,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];A=ROOT/'results/scaling/analysis_v2';OUT=ROOT/'results/scaling/manuscript_analysis';OUT.mkdir(exist_ok=True)
methods=['reactive','probe_variance','direct_variance','target'];df=pd.read_csv(A/'all_workflows.csv');df=df[df.method.isin(methods)];assert len(df)==9600
s=pd.read_csv(A/'summary.csv');s=s[s.method.isin(methods)];co=pd.read_csv(A/'primary_contrasts.csv');co=co[(co['first']=='probe_variance')&(co['second']=='direct_variance')]
df.to_csv(OUT/'all_workflows.csv',index=False);s.to_csv(OUT/'summary.csv',index=False);co.to_csv(OUT/'primary_contrasts.csv',index=False)
json.dump(dict(workflows=len(df),admitted=int(df.admitted.sum()),replacements=int(df.success.sum()),protection='Original prespecified 24-contrast cost adjustment and 0.05/40 success allocation retained conservatively.',data='All outcomes for the four retained workflows; no observations rerun or altered.'),open(OUT/'scope.json','w'),indent=2)
labels={'probe_variance':'Variance probe','direct_variance':'Variance direct','target':'Target direct'};colors=['#00897b','#ef6c00','#6a1b9a'];fig,ax=plt.subplots(1,3,figsize=(12,3.4))
for (method,label),color in zip(labels.items(),colors):
 g=s[(s.environment=='favorable')&(s.L==15360000)&(s.method==method)].sort_values('C');ax[0].plot(g.C,g.additional,'o-',label=label,color=color);ax[1].plot(g.C,g.replacements/g.n,'o-',color=color);ax[2].plot(g.C,g.saving_percent,'o-',color=color)
for a in ax:a.set_xscale('log',base=2);a.set_xticks([2,8,32,128,512,2048],[2,8,32,128,512,2048]);a.set_xlabel('Contexts');a.grid(alpha=.2)
ax[0].set_yscale('log');ax[0].set_ylabel('Additional acquisition cost');ax[1].set_ylabel('Replacement proportion');ax[1].set_ylim(-.02,1.05);ax[2].set_ylabel('Total savings versus reactive (%)');ax[2].axhline(0,color='black',lw=.7);fig.legend(loc='lower center',ncol=3,frameon=False,bbox_to_anchor=(.5,-.02));fig.tight_layout(rect=[0,.12,1,1]);fig.savefig(ROOT/'figures/scaling_paper_primary.pdf',bbox_inches='tight');fig.savefig(ROOT/'figures/scaling_paper_primary.png',dpi=160,bbox_inches='tight');plt.close(fig)
contexts=[2,8,32,128,256,512,1024,2048];horizons=[6000,120000,960000,15360000];fig,axes=plt.subplots(1,3,figsize=(11.4,4.1),sharey=True)
for ax,(method,label) in zip(axes,labels.items()):
 g=s[(s.environment=='favorable')&(s.method==method)].set_index(['C','L']);values=np.array([[g.loc[(C,L),'saving_percent'] for L in horizons] for C in contexts]);im=ax.imshow(values,aspect='auto',cmap='RdBu',vmin=-12,vmax=12)
 for i,C in enumerate(contexts):
  for j,L in enumerate(horizons):
   row=g.loc[(C,L)];ax.text(j,i,f"{int(row.replacements)}/{int(row.n)}",ha='center',va='center',fontsize=8,color='white' if abs(values[i,j])>7 else 'black')
 ax.set_title(label,fontsize=10);ax.set_xticks(range(4),['6k','120k','960k','15.36m']);ax.set_xlabel('Remaining deployment rounds');ax.set_yticks(range(8),contexts)
axes[0].set_ylabel('Contexts');fig.subplots_adjust(left=.07,right=.88,bottom=.15,top=.88,wspace=.12);bar=fig.colorbar(im,cax=fig.add_axes([.9,.16,.018,.7]));bar.set_label('Total saving versus reactive (%)');fig.savefig(ROOT/'figures/scaling_paper_boundary.pdf',bbox_inches='tight');fig.savefig(ROOT/'figures/scaling_paper_boundary.png',dpi=160,bbox_inches='tight');plt.close(fig)
print('Manuscript analysis: 9600 workflows, four retained methods; original multiplicity protection unchanged.')
