"""Mechanism diagnostics; these are not new confirmation contracts."""
from pathlib import Path
import numpy as np,pandas as pd,json
from scipy.special import xlogy
from scipy.stats import binom
from scipy.optimize import brentq
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from audit_exact import exact
from audit_design import AOUT
ROOT=AOUT.parent.parent;OUT=AOUT/'analysis';OUT.mkdir(exist_ok=True);FIG=ROOT/'figures';FIG.mkdir(exist_ok=True)
z=exact('shared_shocks');b=z['risk_reactive'];q=z['risk_wait2'];c0=z['wait_reactive'];c1=z['wait_wait2'];v0=b*(1-b);v1=q*(1-q)
rows=[]
for a in [.10,.15,.20,.25,.28,.30]:
 star=(.15-(1-a)*b)/a;d=dict(a=a,q=q,qstar=star,direct_probe_factor=1+(1-a)*c0/(a*c1))
 if q<star<1:
  kl=q*np.log(q/star)+(1-q)*np.log((1-q)/(1-star));ga=(star-q)**2/(2*q*(1-q));d.update(KL=kl,Gaussian_KL=ga,exact_probe_asymptotic=c1*np.log(1/.05)/kl,Gaussian_probe_asymptotic=c1*np.log(1/.05)/ga,status='interior')
 else:d.update(status='baseline alone' if star>=1 else 'not strictly admissible')
 rows.append(d)
pd.DataFrame(rows).to_csv(OUT/'gaussian_information.csv',index=False)
a=.2;w=np.array([1-a,a]);v=np.array([v0,v1]);c=np.array([c0,c1]);geo=[]
for m0 in [0,30,300,3000,30000]:
 m=np.array([m0,0.])
 for B in [100,300,1000,3000,10000,30000]:
  def alloc(lam):return np.maximum(w*np.sqrt(v/(lam*c))-m,0)
  lam=brentq(lambda x:float(c@alloc(np.exp(x))-B),-50,20);n=alloc(np.exp(lam));n_direct=B*w/float(c@w);opt=float(np.sum(w*w*v/(m+n)));direct=float(np.sum(w*w*v/(m+n_direct)));geo.append(dict(standing_baseline=m0,budget=B,n_baseline=n[0],n_probe=n[1],variance_opt=opt,variance_direct=direct,ratio=opt/direct,all_probe_threshold=c1*w[1]/w[0]*m0*np.sqrt(v1*c0/(v0*c1))))
pd.DataFrame(geo).to_csv(OUT/'information_geometry.csv',index=False)
# Long-tail evidence support under natural-arrival histories, not a physical experiment.
tail=[]
for freq in [.5,.1,.01,.001,.0001]:
 N=6000;need=3000;tail.append(dict(context_frequency=freq,total_legacy=N,expected_context_records=N*freq,probability_at_least_3000=float(binom.sf(need-1,N,freq)),mean_natural_arrivals_for_3000=need/freq,stratified_context_records=need,stratified_repayment_horizon=need*c1/(freq*2*z["missing"]*a),natural_repayment_horizon_if_other_records_unused=need*c1/(freq**2*2*z["missing"]*a),all_probe_local_budget=c1*w[1]/w[0]*N*freq*np.sqrt(v1*c0/(v0*c1))))
pd.DataFrame(tail).to_csv(OUT/'long_tail.csv',index=False)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(1,3,figsize=(12,3.6),layout='constrained')
g=pd.DataFrame(geo)
for m in [0,300,3000]:
 d=g[g.standing_baseline==m];axs[0].semilogx(d.budget,d.ratio,'o-',label=f'{m:,} standing')
axs[0].set(xlabel='Additional cost budget',ylabel='Optimal / direct local variance',title='A. Reuse and allocation');axs[0].legend(fontsize=8)
d=pd.DataFrame(rows);d=d[d.status=='interior'];axs[1].semilogy(d.a,d.exact_probe_asymptotic,'o-',label='Bernoulli KL');axs[1].semilogy(d.a,d.Gaussian_probe_asymptotic,'s--',label='Local Gaussian');axs[1].set(xlabel='Replacement probability',ylabel='Leading acquisition cost',title='B. Approximation limits');axs[1].legend(fontsize=8)
t=pd.DataFrame(tail);axs[2].loglog(t.context_frequency,t.mean_natural_arrivals_for_3000,'o-',label='Natural arrival');axs[2].axhline(3000,color='C1',ls='--',label='Chosen context');axs[2].set(xlabel='Context frequency',ylabel='Episodes to obtain 3,000 context records',title='C. Long-tail support');axs[2].legend(fontsize=8)
fig.savefig(FIG/'probe_tradeoffs.pdf');fig.savefig(FIG/'probe_tradeoffs.png',dpi=180);plt.close(fig)
if (OUT/'pareto.csv').exists():
 d=pd.read_csv(OUT/'pareto.csv');d=d[(d.split=='confirmation_reuse')&(d.L==60000)];fig,axs=plt.subplots(1,3,figsize=(11,4.2));names={'design':'Probe','direct_plausible':'Plausible direct','direct_best':'Empirical direct','reactive':'Reactive','balanced':'Balanced','frozen65':'Frozen .65','direct65':'Direct .65','frozen80':'Frozen .80','frozen90':'Frozen .90','variance':'Variance'};order=list(names)
 for ax,(case,r) in zip(axs,d.groupby('case')):
  for i,method in enumerate(order):
   x=r[r.method==method].iloc[0];ax.scatter(x.acquisition/1000,x.deployment,marker='o' if x.on_front else 'x',s=35,color=plt.get_cmap('tab10')(i),label=names[method])
  ax.set(title=case,xlabel='Acquisition (thousand units)',ylabel='Deployment deadline');ax.margins(.12)
 handles,labels=axs[0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=5,fontsize=8,frameon=False);fig.subplots_adjust(bottom=.27,wspace=.35,top=.88)
 fig.savefig(FIG/'probe_pareto.pdf',bbox_inches='tight');fig.savefig(FIG/'probe_pareto.png',dpi=180,bbox_inches='tight')
print(pd.DataFrame(rows).to_string(index=False));print(pd.DataFrame(tail).to_string(index=False))
