"""Frozen paired contrasts; evaluator uncertainty reported separately."""
from prospective import *
from scipy.stats import t,beta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

LABEL={'reactive':'Reactive','adaptive':'Prospective','direct_seq':'Sequential direct','family_seq':'Sequential family','variance_seq':'Variance allocation','fixed65':'Fixed .65','fixed50':'Fixed .50','no_gate':'No economic gates'}

def analyze(split='confirmation'):
 collect(split);df=pd.read_csv(P/split/'summary.csv');out=P/split
 # Fresh evaluator, independent of the evaluator inspected during development.
 for regime in REGIMES:
  ep=P/f'evaluation_confirmation_{regime}.npz'
  if not ep.exists():
   w=worlds(500000,[89403,REGIMES.index(regime)],regime);pp=np.bincount(w['h'],minlength=27)/500000;jj=np.array([np.bincount(w['h'],weights=outcome(w,a)['failure'],minlength=27)/500000 for a in range(17)]).T;np.savez_compressed(ep,p=pp,joint=jj,n=500000)
  truth=dict(np.load(ep))
  for i,row in df[df.regime==regime].iterrows():
   path=out/f'{regime}_{row.seed}_{row.H}_{row.method}.json';d=json.loads(path.read_text())
   if d['admitted']:
    pol=np.array(d['policy']);df.loc[i,'risk']=float(np.sum(pol*truth['joint']));df.loc[i,'wait']=float(np.einsum('h,ha,a',truth['p'],pol,DEAD))
 df['driver_total_wait']=df['total_wait'];df['total_wait']=df.acquisition+df.H*df.wait.fillna(0);df['total_seconds']=.002*df.total_wait+df.cpu_seconds
 df.to_csv(out/'independent_evaluation.csv',index=False)
 rows=[];pairs=[];NBOOT=50000
 for (regime,H),g in df.groupby(['regime','H']):
  baseline=g[g.method=='reactive'].set_index('seed').sort_index();ad=baseline.admitted.astype(int);n=len(ad);lb=0. if not ad.sum() else float(beta.ppf(.025,ad.sum(),n-ad.sum()+1));rng=np.random.default_rng([89401,REGIMES.index(regime),int(H)]);ix=rng.integers(0,n,(NBOOT,n))
  costs={}
  for m,gg in g.groupby('method'):
   x=gg.set_index('seed').sort_index();assert x.index.equals(baseline.index);a=x.admitted.astype(int).to_numpy();base=x.acquisition.to_numpy();wait=x.wait.fillna(0).to_numpy();cpu=x.cpu_seconds.to_numpy();total=base+H*wait;C=total.sum()/(H*a.sum()) if a.sum() else np.nan;costs[m]=(total/H,cpu/H,a)
   rows.append(dict(regime=regime,H=H,method=m,n=n,admissions=int(a.sum()),admission_lower=lb,admission_requirement_met=lb>=.9,upgrades=int(x.upgraded.sum()),planning_mean=float(x.planning_n.mean()),extra_wait_mean=float(x.extra_wait.mean()),acquisition_mean=float(base.mean()),wait_mean=float(x.wait.mean()),cost_per_completed_round=C,cost_seconds_per_round=(.002*total+cpu).sum()/(H*a.sum()) if a.sum() else np.nan,cpu_mean=float(cpu.mean()),family_batches=int(x.family_batches.sum()),direct_batches=int(x.direct_batches.sum()),max_risk=float(x.risk.max()),baseline_gates=int((x.reason=='baseline_margin_gate').sum()),preplanning_gates=int((x.reason=='preplanning_budget_gate').sum())))
  for m in METHODS:
   if m=='adaptive':continue
   aa,ac,adm=costs['adaptive'];bb,bc,badm=costs[m];assert np.array_equal(adm,badm)
   v=aa-bb;mean=float(v.sum()/adm.sum());boot=v[ix].sum(1)/adm[ix].sum(1);lo,hi=np.quantile(boot,[.025,.975]);critical=t.ppf(1-.05/(2*56),n-1);se=float(v.std(ddof=1)/np.sqrt(n));adjust=critical*se/adm.mean()
   # Conservative MC allowance: gain range <=6, simultaneous across <=3840 selected policies.
   mc=6*np.sqrt(np.log(2*3840/.05)/(2*500000))
   pairs.append(dict(regime=regime,H=H,comparator=m,delta=mean,bootstrap_lower=lo,bootstrap_upper=hi,bonferroni_student_lower=mean-adjust,bonferroni_student_upper=mean+adjust,evaluator_allowance=mc,upper_with_evaluator=mean+adjust+mc,lower_with_evaluator=mean-adjust-mc,delta_seconds_per_round=.002*mean+(ac-bc).sum()/adm.sum(),delta_seconds_6ms=.006*mean+(ac-bc).sum()/adm.sum()))
 summary=pd.DataFrame(rows);paired=pd.DataFrame(pairs);summary.to_csv(out/'aggregate.csv',index=False);paired.to_csv(out/'paired.csv',index=False)
 # Direct reactive can spend all .05 on its one test. Additional sensitivity, no retuning.
 liberal=[]
 for path in out.glob('*_reactive.json'):
  d=json.loads(path.read_text());z=dict(np.load(path.with_suffix('.npz')));keep=z['kind']==0;y=z['failure'][keep];cost=DEAD[z['action'][keep]];nn=len(y)
  for qn in range(BATCH,nn+1,BATCH):
   if log_e(qn,int(y[:qn].sum()))>=np.log(20):nn=qn;break
  liberal.append(dict(regime=d['regime'],H=d['H'],seed=d['seed'],n=nn,acquisition=float(cost[:nn].sum()),reduction=d['baseline_wait']-float(cost[:nn].sum())))
 pd.DataFrame(liberal).to_csv(out/'reactive05_sensitivity.csv',index=False)
 # Primary table: all workflows at both long horizons; short horizons are identical waiting.
 tex=[]
 for regime in REGIMES:
  tex.append('\\multicolumn{6}{l}{'+('Independent group modes' if regime==REGIMES[0] else 'Shared shocks')+'}\\\\')
  for m in METHODS:
   a=summary[(summary.regime==regime)&(summary.H==60000)&(summary.method==m)].iloc[0];b=summary[(summary.regime==regime)&(summary.H==120000)&(summary.method==m)].iloc[0]
   tex.append(f"{LABEL[m]} & {a.cost_per_completed_round:.3f} & {int(a.upgrades)}/60 & {b.cost_per_completed_round:.3f} & {int(b.upgrades)}/60 & {b.cpu_mean:.3f}\\\\")
 (ROOT/'manuscript/tables/prospective_cost.tex').write_text('\n'.join(tex)+'\n')
 tex=[]
 for _,r in paired[(paired.H>=60000)&paired.comparator.isin(['reactive','direct_seq','variance_seq','fixed65'])].iterrows():
  tex.append(f"{'Ind.' if r.regime==REGIMES[0] else 'Shared'} & {int(r.H)//1000}k & {LABEL[r.comparator]} & {r.delta:+.3f} & [{r.bootstrap_lower:+.3f}, {r.bootstrap_upper:+.3f}] & [{r.lower_with_evaluator:+.3f}, {r.upper_with_evaluator:+.3f}]\\\\")
 (ROOT/'manuscript/tables/prospective_pairs.tex').write_text('\n'.join(tex)+'\n')
 fig,axs=plt.subplots(1,2,figsize=(10,3.5),sharey=True)
 for ax,regime in zip(axs,REGIMES):
  for m in ['reactive','adaptive','direct_seq','variance_seq','fixed65']:
   x=summary[(summary.regime==regime)&(summary.method==m)].sort_values('H');ax.plot(x.H,x.cost_per_completed_round,'o-',label=LABEL[m],lw=1.6,ms=4)
  ax.set_xscale('log');ax.set_title('Independent modes' if regime==REGIMES[0] else 'Shared shocks');ax.set_xlabel('Assumed usable deployment rounds');ax.grid(alpha=.2)
 axs[0].set_ylabel('Acquisition-inclusive waiting / completed round');axs[1].legend(fontsize=8);fig.tight_layout();fig.savefig(ROOT/'figures/prospective_frontier.pdf');plt.close(fig)
 print(summary[['regime','H','method','admissions','upgrades','cost_per_completed_round','cpu_mean']].to_string(index=False));print(paired[(paired.H>=60000)&(paired.comparator=='reactive')].to_string(index=False))

if __name__=='__main__':analyze(sys.argv[1] if len(sys.argv)>1 else 'confirmation')
