import numpy as np
KINDS=['control','baseline_shift','mixture_shift','adverse_shift']
def contract(i,reps=120,seed_base=4100000,contexts=None):
 cell=i//reps;j=i%reps;kind=KINDS[cell//2];quota=[192,1536][cell%2];seed=seed_base+i;rng=np.random.default_rng(seed);C=int(rng.choice([32,128])) if contexts is None else contexts;tariff=float(rng.choice([4.,8.]));prior=int(rng.choice([3000,6000]))
 p=rng.uniform(.65,.85,C);b=rng.uniform(.085,.095,C) if kind=='baseline_shift' else rng.uniform(.02,.035,C)
 q=rng.uniform(*{'control':(.18,.28),'baseline_shift':(.10,.20),'mixture_shift':(.16,.24),'adverse_shift':(.45,.55)}[kind],C);a=.4 if kind in ['mixture_shift','adverse_shift'] else .2
 cost=np.stack([rng.uniform(.9*tariff,1.1*tariff,C),rng.uniform(1.8,2.2,C)],-1);w=rng.lognormal(0,.6,C);w/=w.sum()
 return dict(seed=seed,C=C,cell=f'{kind}_{quota}',kind=kind,quota=quota,tariff=tariff,p=p.tolist(),b=b.tolist(),q=q.tolist(),costs=cost.tolist(),weights=w.tolist(),prior=[prior]*C,target=a,L=float(10*quota*C),budget=float(quota*C))
