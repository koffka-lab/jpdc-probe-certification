"""Exploratory multiplicity and composition checks at 6144 bills."""
from itertools import combinations
import pandas as pd,numpy as np
from scipy.stats import t
from queues import P,METHODS,eligible
def stats(design,case,ids,bill,q,planned):
    ok=eligible(case)[ids]
    values=(ok[:,None,:]*q).sum(-1).astype(float)
    for first,second in combinations(range(5),2):
        for key,data in [('true',values),('billed',bill.sum(-1).astype(float))]:
            d=data[:,second]-data[:,first]
            sd=d.std(ddof=1)/np.sqrt(len(d))
            x=d.mean()
            delta=sd*t.ppf(.975,len(d)-1)
            adj=sd*t.ppf(1-.025/20,len(d)-1) if planned else np.nan
            yield dict(panel=design,method=METHODS[second],base=METHODS[first],metric=key,
                       gain=x,lo=x-delta,hi=x+delta,lo20=x-adj,hi20=x+adj,positive=sum(d>0),negative=sum(d<0))
rows=[]
for case in ['sql','webp']:
    a=np.load(P/(case+'.npz'))
    x=a['trace'][1]
    rows+=list(stats(case,case,a['ids'],x[...,1],x[...,2],True))
a=np.load(P/'robustness.npz')
for i,v in enumerate(['0.6.1','1.5.0','1.6.0','unique']):
    rows+=list(stats(v,'webp',a['ids'][i],a['billed'][i],a['approval'][i],False))
df=pd.DataFrame(rows)
df.to_csv(P/'pairwise.csv',index=False)
print(df.query("method=='interleave' and base=='switch' or method=='switch' and base=='direct' and panel in ['sql','webp']").round(4).to_string(index=False))
