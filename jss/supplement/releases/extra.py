"""Secondary path costs and the release trade-off figure."""
import numpy as np,pandas as pd
from evaluate import indices,P
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
    idx,_=indices()
    times=np.concatenate([np.load(P/f'time_{i}.npz')['ns'] for i in range(4)],axis=0)
    controller=pd.read_csv(P/'switch_controller.csv').groupby('method').us_per_candidate.median()
    rows=[];billing=[]
    for cap in [24,48,96]:
        with np.load(P/f'switch_{cap}.npz') as data:
            z=data['trace'].astype(np.int32);names=data['names']
        d=z[:,:,0];s=z[:,:,2]
        for label,mask in [('both',d[:,:,1]>0),('extra',s[:,:,1]>d[:,:,1]),('neither',s[:,:,1]==0)]:
            rows.append([cap,label,mask.sum(),d[:,:,0][mask].mean(),s[:,:,0][mask].mean()])
        if cap==48:
            ns=np.zeros((256,32,3),dtype=np.int64)
            for j in range(32):
                for k in range(3):
                    tm=np.pad(times[j,k][idx[:,k,:768]].cumsum(1),((0,0),(1,0)))
                    ns[:,j]+=tm[np.arange(256)[:,None],z[:,j%8,:,2+k]]
                # Cross-check the cached sums using only executed indices.
                for b,m in np.ndindex(256,3):
                    calls=z[b,j%8,m,2:]
                    direct_sum=sum(int(times[j,k,idx[b,k,:n]].sum()) for k,n in enumerate(calls))
                    assert ns[b,j,m]==direct_sum
            paired=np.tile(d[:,:,1]>0,(1,4))
            assert int(paired.sum())==3104
            assert np.all(ns[:,:,2][paired]<=ns[:,:,0][paired])
            print('The switch never increased measured query cost on the 3,104 direct successes across versions.')
            for n,t in zip(names,ns.mean((0,1))/1000):
                billing.append([n,t,controller[n],t+controller[n]])
    frame=pd.DataFrame(rows,columns=['cap','status','count','direct','switched'])
    frame.to_csv(P/'paths.csv',index=False,float_format='%.12g')
    pd.DataFrame(billing,columns=['method','query_us','controller_us','combined_us']).to_csv(P/'switch_time.csv',index=False,float_format='%.12g')
    frame=frame.query('cap==48')
    direct='#91431D';sw='#006966';ink='#17364D';gray='#C9D4D6'
    plt.rcParams.update({'font.size':9,'text.color':ink,'axes.labelcolor':ink,'axes.titlecolor':ink,'xtick.color':ink,'ytick.color':ink,'pdf.fonttype':42})
    fig,(a,b)=plt.subplots(1,2,figsize=(7.0,2.6),gridspec_kw={'width_ratios':[1,1.2]})
    for ax,title in [(a,'A   Approval by call cap'),(b,'B   Charges at the 768-call cap')]:
        ax.set_title(title,loc='left',weight='bold',fontsize=10,pad=9)
        ax.spines[['top','right','left']].set_visible(False)
        ax.spines['bottom'].set_color(gray);ax.tick_params(length=0,pad=5)
        ax.set_axisbelow(True);ax.grid(axis='y',lw=.55,color=gray)
    r=pd.read_csv(P/'switch_summary.csv').sort_values('cap')
    for color,name,style,title in [(direct,'direct_per_call','o--','Direct'),(sw,'switch_joint','s-','Switch')]:
        y=r.loc[r.method==name,'rate'].to_numpy()*100
        a.plot(range(3),y,style,c=color,lw=1.8,markersize=5,label=title)
    a.set_xticks([0,1,2],['384','768','1,536']);a.set_xlim(-.15,2.15);a.set_ylim(23,53)
    a.set_xlabel('Available calls');a.set_yticks([25,30,35,40,45,50],[f'{v}%' for v in (25,30,35,40,45,50)])
    a.legend(loc='upper left',frameon=False,fontsize=8,borderpad=.1)
    for offset,series,col in [(-.18,'direct',direct),(.18,'switched',sw)]:
        bars=b.bar(np.arange(3)+offset,frame[series],.34,color=col)
        b.bar_label(bars,fmt='%.0f',fontsize=8,padding=2)
    b.set_ylim(0,770);b.set_yticks([0,200,400,600]);b.set_ylabel('Mean billed calls')
    b.set_xticks(range(3),['Both\n(776)','Switch only\n(129)','Neither\n(1,143)'])
    fig.subplots_adjust(left=.068,bottom=.21,top=.84,right=.99,wspace=.40)
    out=P.parent.parent/'figures';out.mkdir(exist_ok=True)
    fig.savefig(out/'release.pdf',bbox_inches='tight',pad_inches=.04)
    plt.close(fig)
if __name__=='__main__':main()
