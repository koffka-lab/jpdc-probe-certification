"""Vector figures generated from exported numeric tables."""
import matplotlib as mp
mp.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from pathlib import Path
p=Path(__file__).resolve().parent
out=p.parent/'figures';out.mkdir(exist_ok=True)
mp.rcParams.update({'font.size':10.2,'axes.spines.top':False,'axes.spines.right':False,
'axes.edgecolor':'#93a4b4','axes.labelcolor':'#19354c','text.color':'#19354c','xtick.color':'#284052','ytick.color':'#284052',
'pdf.fonttype':42,'axes.titleweight':'bold','axes.titlesize':11,'axes.titlepad':10})
def save(f,fn):
    f.savefig(out/f'{fn}.pdf',bbox_inches='tight',pad_inches=.06,metadata={'CreationDate':None,'ModDate':None});plt.close(f)
cmap=LinearSegmentedColormap.from_list('green',['#edf3f6','#81cdc2','#006960'])
a=pd.read_csv(p/'results/contrasts.csv').query("method=='joint' and reference=='budget'")
fig,ax=plt.subplots(1,2,figsize=(8,2.58),constrained_layout=True)
for w,axis in enumerate(ax):
    d=a[a.warm==w].pivot(index='cap',columns='share',values='dy').values
    axis.imshow(d,cmap=cmap,vmin=0,vmax=.9,aspect='auto')
    for i,j in np.ndindex(d.shape):
        axis.text(j,i,f'{d[i,j]:.3f}',ha='center',va='center',color='white' if d[i,j]>.65 else '#102d45',fontweight='bold')
    axis.set(xticks=range(4),yticks=range(3),xticklabels=['25%','50%','75%','100%'],yticklabels=['16','40','80'],xlabel='Shared share of total ceilings'.replace('Shared share','Available fraction'))
    if not w:axis.set_ylabel('Individual cap')
    axis.set_title(['A   No prior tests','B   One prior batch per action'][w],loc='left')
    axis.tick_params(length=0)
    for sp in axis.spines.values():sp.set_visible(False)
save(fig,'portfolio')
g=pd.read_csv(p/'results/services.csv')
fig,ax=plt.subplots(1,2,figsize=(8.3,3.22))
fig.subplots_adjust(top=.84,bottom=.32,wspace=.24)
for i,sv in enumerate(['compression','retrieval']):
    axis=ax[i]
    for m,label,col,sym,style in [('budget','Budget marginal','#a85a1d','s','--'),('joint','Joint','#183e63','o','-'),('direct_order','Direct with stopping','#008172','^','-.')]:
        z=g.query('service==@sv and method==@m and allowance==1536')
        axis.plot(z.epsilon,z.calls,marker=sym,markersize=4,ls=style,lw=1.6,color=col,label=label)
    axis.set(ylim=(-15,1150),xticks=[.05,.25,.45,.65,.85],xlabel='Allowed failure probability')
    axis.set_title(['A   Telemetry compression','B   Ranked retrieval'][i],loc='left')
    axis.grid(axis='y',color='#dbe4e8');axis.set_axisbelow(True)
    if i==0:axis.set_ylabel('Calls charged')
fig.legend(*ax[0].get_legend_handles_labels(),loc='lower center',ncol=3,frameon=False)
save(fig,'services')
# Break-even on the fixed full-cap populations.
fig,ax=plt.subplots(1,2,figsize=(8.25,3.0))
fig.subplots_adjust(wspace=.4,bottom=.2)
r=pd.read_csv(p/'results/renewal.csv').query("method=='joint' and cap==40 and share==1")
for v,c,l in [(0,'#a85a1d','--'),(500,'#173c60','-'),(1000,'#008172','-.')]:
    rr=r[r.value_per_pass==v]
    ax[0].plot(100*rr.renewal_fraction,rr.warm_minus_cold,label=f'{v:,}',color=c,lw=1.8,ls=l)
    ax[0].scatter(100*rr.critical_fraction.iloc[0],0,s=28,color=c,zorder=5)
ax[0].axhline(0,color='#8396a3',lw=1)
ax[0].set(xlabel='Renewal charge (%)',ylabel='Net gain from reuse (tokens)',xticks=[0,25,50,75,100])
ax[0].legend(frameon=False,ncol=3,fontsize=8,loc='lower left',handlelength=1.3,columnspacing=1)
ax[0].set_ylim(-900,800)
ax[0].set_title('A   Value per qualification',loc='left')
X=np.load(p/'results/blocks.npz')['trace']
for m,name,c,l in [(2,'Marginal','#a85a1d','--'),(3,'Joint','#173c60','-'),(7,'Direct stop','#008172','-.')]:
    total=X[:,0,1,3,m,:,0].sum(-1)
    ax[1].step(np.sort(total),np.arange(300,0,-1)/300,where='pre',lw=1.8,ls=l,color=c,label=name)
ax[1].set(xlabel='Total testing tokens',ylabel='Fraction at or above cost',ylim=(0,1.04))
ax[1].legend(frameon=False,fontsize=8,loc='upper right')
ax[1].set_title('B   Expenditure across queues',loc='left')
for a in ax:a.grid(axis='y',color='#dbe4e8');a.set_axisbelow(True)
save(fig,'economics')
