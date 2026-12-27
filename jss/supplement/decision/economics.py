"""Exploratory pairwise Fieller intervals for positive added yield and manuscript figure."""
from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import t
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from queues import P,eligible,BUDGETS,METHODS
out=P.parent.parent/'figures'
out.mkdir(exist_ok=True)
fig,axes=plt.subplots(1,2,figsize=(7,2.74))
rows=[]
for ax,case in zip(axes,['sql','webp']):
    z=np.load(P/(case+'.npz'))
    ok=eligible(case)[z['ids']]
    for bud,tr in zip(BUDGETS,z['trace']):
        for m in range(1,5):
            d=tr[:,m].astype(int)-tr[:,0]
            x=(ok*d[...,2]).sum(1)
            y=d[...,1].sum(1)
            (vx,c),(_,vy)=np.cov([x,y])/len(x)*t.ppf(.975,len(x)-1)**2
            a,b=x.mean(),y.mean()
            A,B,C=a*a-vx,-2*(a*b-c),b*b-vy
            if A>0 and a>0:
                lo,hi=sorted(np.roots([A,B,C]))
                assert np.isreal(lo) and np.isreal(hi)
                status='positive gain'
            else:
                lo,hi=np.nan,np.nan
                status='no positive denominator established'
            rows.append([case,bud,METHODS[m],a,b,b/a if a>0 else np.nan,lo,hi,status])
    paired=pd.read_csv(P/(case+'_paired.csv'))
    for j,(m,bc,title,color,symbol) in enumerate([('switch','direct','Switch minus direct','#006B69','o'),('interleave','switch','Interleaving minus switch','#AE4B23','s')]):
        g=paired.query("method==@m and base==@bc and metric=='qualified'").sort_values('budget')
        ax.errorbar(np.arange(3)+.13*(j-.5),g.gain,yerr=[g.gain-g.low,g.high-g.gain],marker=symbol,lw=1.5,color=color,ms=4.7,capsize=3,label=title)
    ax.axhline(0,color='#72828D',lw=.8)
    ax.spines[['top','right','left','bottom']].set_visible(False)
    ax.set_xticks(range(3),['3,072','6,144','12,288'])
    ax.set_yticks([-.5,0,.5,1.,1.5])
    ax.set_ylim(-.75,1.6)
    ax.tick_params(length=0,labelsize=8)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#dce4ea',lw=.6)
    ax.set_title('SQLite' if case=='sql' else 'WebP',loc='left',color='#17364D',fontsize=10,fontweight='bold')
    ax.set_xlabel('Billed calls available per queue',fontsize=8)
axes[0].set_ylabel('Change in true approvals',fontsize=8)
fig.legend(*axes[0].get_legend_handles_labels(),loc='lower center',ncol=2,frameon=False,fontsize=8,bbox_to_anchor=(.5,-.01))
fig.tight_layout(rect=[0,.10,1,1],pad=.55,w_pad=1.4)
fig.savefig(out/'decision.pdf',metadata={'CreationDate':None,'ModDate':None})
df=pd.DataFrame(rows,columns='workload budget policy extra_approvals extra_bill crossing lower upper status'.split())
df.to_csv(P/'incremental.csv',index=False)
print(df[df.policy=='switch'].round(2).to_string(index=False))
