"""Post-hoc prevalence sensitivity, paired across layout and budget.
The eligible and ineligible layouts have equal weights within each class.
"""
import numpy as np
from pathlib import Path
import pandas as pd
from evaluate import population,W
P=Path(__file__).resolve().parent
risks=population()[:8].mean(-1)
bad=(risks@W>.15)|(risks.max(-1)>.25)
assert np.array_equal(bad,np.arange(8)<4)
idx=np.random.default_rng(5636261).integers(256,size=(10000,256))
results=[]
for cap in [24,48,96]:
    z=np.load(P/f'switch_{cap}.npz')['trace'].astype(int)
    comp=np.load(P/f'trace_{cap}.npz')['trace'][:,:8,2,1].astype(int)
    direct=z[:,:,0,1];switch=z[:,:,2,1]
    delta=z[:,:,2,0]-z[:,:,0,0]
    with_bad=delta[:,bad].mean(1)
    with_good=delta[:,~bad].mean(1)
    a=with_bad[idx].mean(1);b=with_good[idx].mean(1)
    assert np.min(a)>0 and np.max(b)<0
    lo,hi=np.percentile(-b/(a-b),[2.5,97.5])
    x=-with_good.mean()/(with_bad.mean()-with_good.mean())
    price=delta.sum()/(switch-direct).sum()
    extra=(switch-direct).sum(0)
    results.append([cap,with_bad.mean(),with_good.mean(),x,lo,hi,price,(switch>comp).sum(),
                    (switch<comp).sum(),(direct>comp).sum(),(direct<comp).sum(),*extra])
names='cap change_bad change_good break_even_fraction lower upper value switch_gains_vs_component switch_losses_vs_component direct_gains_vs_component direct_losses_vs_component'.split()+['additional_layout_'+str(i) for i in range(8)]
df=pd.DataFrame(results,columns=names)
df.to_csv(P/'case_mix.csv',float_format='%.12g',index=False)
print(df.to_string(index=False))
