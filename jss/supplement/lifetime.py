"""Exploratory pricing via charged prefixes and disjoint final request indices."""
from pathlib import Path
from cases.unpack import unpack
import pandas as pd, numpy as np
import math
unpack()
P=Path(__file__).resolve().parent
O=P/'results'
df=pd.read_csv(P/'cases'/'observations.csv')
ref=pd.read_csv(P/'cases'/'fallback.csv')
T=pd.read_csv(O/'contexts.csv')
w=np.array([.5,.3,.2])
z=[math.sqrt(v) for v in w]
fixed=[];n=[0]*3
for t in range(1,193):
    j=max(range(3),key=lambda j:t*z[j]/sum(z)-n[j])
    fixed.extend([j]*16);n[j]+=1
fixed=np.array(fixed)
rows=[]
for service in ['compression','retrieval']:
    data={};savings=[]
    for ctx in [0,1]:
        a=df[(df.service==service)&(df.context==ctx)].pivot(index='replicate',columns='action',values='elapsed_ns').values/1000.
        r=ref[(ref.service==service)&(ref.context==ctx)].sort_values('replicate').elapsed_ns.to_numpy()/1000.
        order=np.random.default_rng(78244+ctx+5*(service=='retrieval')).choice(3,size=len(r),p=w)
        # Charge the complete reference answer for every validation query in retrieval.
        calls=np.arange(3072)
        data[ctx]={}
        for route,acts in (('fixed',fixed),('pooled',order[:3072])):
            cost=a[calls,acts]+(r[:3072] if service=='retrieval' else 0.)
            data[ctx][route]=np.r_[0,np.cumsum(cost)]
        savings.extend((r[3072:]-a[3072:]@w).tolist())
    d=np.mean(savings)
    for (m,b,e),g in T[T.service==service].groupby(['method','allowance','epsilon']):
        if m.startswith('adapt'):continue
        test=sum(data[int(a.context)]['pooled' if m.startswith('direct') else 'fixed'][int(a.calls)] for _,a in g.iterrows())
        passed=g.pass_context.min()
        for extra in (0,1000,10000):
            h=math.ceil((test+extra)/d) if passed and d>0 else None
            if h:
                assert (h-1)*d<test+extra<=h*d
            rows.append((service,m,b,e,passed,g.calls.sum(),test,d,extra,h))
R=pd.DataFrame(rows,columns='service method allowance risk qualified calls validation_us saved_us_per_deployment surcharge_us break_even_calls'.split())
R.to_csv(O/'lifetime.csv',index=False,float_format='%.10g')
print(R.query("service=='retrieval' and allowance==1536 and risk==0.2 and method in ['joint','direct_order']").to_string(index=False))
print(R.groupby('service').saved_us_per_deployment.mean())
