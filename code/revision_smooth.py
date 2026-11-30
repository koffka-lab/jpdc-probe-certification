"""Bounded smooth group gradients: binary-event versus missing-mass surrogates."""
from revision_core import *

def run():
 rows=[];b=np.array([-.75,0.,.5]);minimum=1-abs(np.exp(-1j*b).mean());theta0=1.5;T=1000;eta=.1;F0=float((1-np.cos(theta0-b)).mean());first=2*(F0-minimum)/(eta*T)
 for regime in REGIMES:
  for contract in range(30):
   c=build(contract,regime)
   for method in ['cheap9','mass9','direct_reactive','heuristic8']:
    pol=np.array(c['methods'][method]['policy']);sd=np.random.SeedSequence([contract,REGIMES.index(regime),METHODS2.index(method),6101]);audit=log_details(9000,sd,regime,pol);q=upper(int(audit['failure'].sum()),9000,DELTA/2);mu=float(np.mean(((audit['counts']==0).mean(1))**2));massupper=min(1.,mu+np.sqrt(np.log(2/DELTA)/(2*9000)))
    for seed in range(5):
     sd=np.random.SeedSequence([contract,seed,REGIMES.index(regime),6102]);w=worlds(T,sd,regime);a=draw_policy(pol,w['h'],np.random.default_rng(subseed(sd,2)));o=outcome(w,a);present=o['counts']>0;theta=theta0;grads=[];errors=[]
     for t in range(T):
      gg=np.sin(theta-b);g=float(gg.mean());G=float((gg*present[t]).mean());grads.append(g*g);errors.append((G-g)**2);theta-=eta*G
     avg=float(np.mean(grads));path=first+float(np.mean(errors));masspath=first+float(np.mean(o['missing_mass']**2));assert avg<=path+1e-12 and path<=masspath+1e-12
     rows.append(dict(regime=regime,contract=contract,seed=seed,method=method,admitted=c['methods'][method]['admitted'],average_gradient_squared=avg,final_gap=float((1-np.cos(theta-b)).mean()-minimum),binary_bound=first+q,mass_bound=first+massupper,pathwise_bound=path,initial_gradient_squared=float(np.sin(theta0-b).mean()**2),first_term=first,event_rate=float(o['failure'].mean()),mass2=float(np.mean(o['missing_mass']**2)),time=float(o['deadline'].sum())))
   print('smooth',regime,contract,flush=True)
 pd.DataFrame(rows).to_csv(V/'smooth_comparison.csv',index=False)
if __name__=='__main__':run()
