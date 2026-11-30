"""Descriptive paired inference, cost-inclusive frontiers, variance and paper tables."""
import os
os.environ['MPLBACKEND']='Agg'
from revision_core import *
from scipy.stats import t as student
import matplotlib.pyplot as plt
TAB=ROOT/'manuscript/tables';FIG=ROOT/'figures';TAB.mkdir(exist_ok=True);FIG.mkdir(exist_ok=True)
NAMES=['cifar10','fashion','femnist','har','spambase','shuttle','sensorless']
SHORT={'uniform9':'Uniform','normalized9':'Normalized','cheap9':'Cost-minimal','direct_reactive':'Direct reactive','direct_r2':'Reserve 2','direct_r4':'Reserve 4','direct_long':'Fixed long','heuristic8':'Heuristic family','fedcs_count':'FedCS objective','cafe':'CAFe deadline','mass9':'Missing mass'}

def ci(x):
 x=np.asarray(x,float);mean=float(np.mean(x));half=float(student.ppf(.975,len(x)-1)*np.std(x,ddof=1)/np.sqrt(len(x))) if len(x)>1 else float('nan');return mean,mean-half,mean+half

def table(name,lines):(TAB/name).write_text('\n'.join(' & '.join(map(str,row))+r' \\' for row in lines)+'\n')
def front(x):
 x=np.asarray(x);return np.array([not np.any(np.all(x<=v+1e-12,axis=1)&np.any(x<v-1e-12,axis=1)) for v in x])

def run():
 from revision_budget_stop import run as hard_budget_study
 hard_budget_study()
 a=pd.read_csv(V/'audit_evaluation.csv');l=pd.read_csv(V/'logger_optimality.csv');b=pd.read_csv(V/'audit_budgets.csv');g=pd.read_csv(V/'grouping_permutations.csv');smooth=pd.read_csv(V/'smooth_comparison.csv');life=pd.read_csv(V/'lifecycle/jobs.csv');d=pd.read_csv(V/'learning/main.csv');assert len(d)==770
 paired=[]
 for regime in REGIMES:
  lines=[]
  for method in METHODS2:
   cells=[]
   for dataset in NAMES:
    x=d[(d.regime==regime)&(d.method==method)&(d.dataset==dataset)];m,lo,hi=ci(x.balanced_accuracy*100);cells.append(f'{m:.1f} $\\pm$ {(hi-lo)/2:.1f}')
   lines.append([SHORT[method]]+cells)
  table('revision_accuracy_'+regime+'.tex',lines)
  for dataset in NAMES:
   sub=d[(d.regime==regime)&(d.dataset==dataset)];ref=sub[sub.method=='direct_reactive'].set_index('seed')
   for method in ['cheap9','normalized9','mass9','heuristic8']:
    x=sub[sub.method==method].set_index('seed').sort_index();ref=ref.sort_index()
    for metric in ['balanced_accuracy','matched_accuracy','simulated_time','bytes','wasted','failure','tail_recall']:
     m,lo,hi=ci(x[metric]-ref[metric]);paired.append(dict(dataset=dataset,regime=regime,method=method,metric=metric,mean=m,low=lo,high=hi,all_admitted=bool(x.admitted.all()),relative=float(x[metric].mean()/ref[metric].mean()-1) if ref[metric].mean()!=0 else np.nan))
 pd.DataFrame(paired).to_csv(V/'paired_learning.csv',index=False)
 lines=[]
 for m in METHODS2:
  x=a[a.method==m];lines.append([SHORT[m],int(x.admitted.sum()),f'{x.retained.mean():.0f}',f'{x.acq_time.mean():.0f}',f'{x.fresh_risk.mean():.3f}',f'{x.fresh_time.mean():.2f}'])
 table('revision_audits.tex',lines)
 lines=[]
 for dataset in NAMES:
  x=g[g.dataset==dataset];lines.append([dataset,f'{x.legacy_ari.mean():.3f}',f'{x.legacy_changed_fraction.mean()*100:.1f}',f'{x.new_ari.mean():.1f}'])
 table('revision_grouping.tex',lines)
 # Prespecified-prefix certificates can also be selected under realized waiting caps.
 caps=[]
 for (regime,seed,method),xx in b.groupby(['regime','seed','method']):
  for cap in [1000,5000,10000,20000,30000,32000,35000,40000,60000]:
   feasible=xx[xx.acq_time<=cap].sort_values('budget');chosen=feasible.iloc[-1] if len(feasible) else None
   caps.append(dict(regime=regime,seed=seed,method=method,waiting_cap=cap,admitted=bool(chosen.admitted) if chosen is not None else False,calibration_records=int(chosen.budget) if chosen is not None else 0,actual_acquisition_time=float(chosen.acq_time) if chosen is not None else 0.,fresh_time=float(chosen.fresh_time) if chosen is not None else np.nan))
 pd.DataFrame(caps).to_csv(V/'audit_expost_resource_caps.csv',index=False)
 # Pair acquisition costs across independently seeded contracts.
 cost=[]
 for regime in REGIMES:
  x=a[a.regime==regime].pivot(index='seed',columns='method');check=l[l.regime==regime]
  row=dict(regime=regime,declared_reduction=ci(check.reduction),nu_min=float(check.nu.min()),nu_max=float(check.nu.max()))
  for metric in ['cal_time','cal_invitations','cal_messages','acq_time']:
   row[metric]=ci(1-x[metric]['cheap9']/x[metric]['normalized9'])
  cost.append(row)
 (V/'cost_intervals.json').write_text(json.dumps(cost,indent=2))
 # Frontier bootstrap keeps paired method outcomes together; no dataset pooling.
 rng=np.random.default_rng(7211);pf=[]
 for dataset in NAMES:
  for regime in REGIMES:
   sub=d[(d.dataset==dataset)&(d.regime==regime)];eligible=[m for m in METHODS2 if sub[sub.method==m].admitted.all()];means=[]
   for jobs in [0,1,10,100]:
    ar=[]
    for method in eligible:
     x=sub[sub.method==method].sort_values('seed');ar.append(np.stack([1-x.balanced_accuracy,x.simulated_time+(x.audit_time/jobs if jobs else 0),x.bytes+(x.audit_bytes/jobs if jobs else 0),x.failure],axis=1))
    arr=np.array(ar);avg=arr.mean(1)
    for dims in [3,4]:
     point=front(avg[:,:dims]);freq=np.zeros(len(eligible))
     for _ in range(1000):freq+=front(arr[:,rng.integers(0,5,5),:dims].mean(1))
     for j,m in enumerate(eligible):pf.append(dict(dataset=dataset,regime=regime,jobs=jobs,dimensions=dims,method=m,nondominated=bool(point[j]),bootstrap_frequency=freq[j]/1000,mean_error=avg[j,0],mean_time=avg[j,1],mean_bytes=avg[j,2],mean_risk=avg[j,3],eligible_methods=len(eligible)))
 pd.DataFrame(pf).to_csv(V/'pareto_stability.csv',index=False)
 match=pd.read_csv(V/'learning/matched.csv');assert len(match)==70;matched=[]
 for dataset in NAMES:
  sub=match[match.dataset==dataset];x=sub[sub['match']=='coverage'].sort_values('seed');y=sub[sub['match']=='random'].sort_values('seed')
  for col in ['bytes','physical_received' if 'physical_received' in x else 'received','selected','simulated_time']:
   assert np.array_equal(x[col].to_numpy(),y[col].to_numpy()),(dataset,col)
  m,lo,hi=ci((x.balanced_accuracy.to_numpy()-y.balanced_accuracy.to_numpy())*100);matched.append(dict(dataset=dataset,accuracy_difference=m,low=lo,high=hi,coverage_failure=float(x.failure.mean()),random_failure=float(y.failure.mean()),received=float(x.received.mean()),selected=float(x.selected.mean())))
 pd.DataFrame(matched).to_csv(V/'matched_resources.csv',index=False);table('revision_matched.tex',[[x['dataset'],f"{x['accuracy_difference']:.2f} [{x['low']:.2f}, {x['high']:.2f}]",f"{x['coverage_failure']:.3f}",f"{x['random_failure']:.3f}"] for x in matched])
 cohorts=pd.read_csv(V/'learning/cohorts.csv');assert len(cohorts)==225;co=[]
 for method in ['cheap9','mass9']:
  for metric in ['balanced_accuracy','unseen_balanced_accuracy','writer_p10','tail_recall']:
   pv=cohorts.pivot(index=['cohort','audit_seed','seed'],columns='method',values=metric);diff=pv[method]-pv.direct_reactive;cohortmeans=diff.groupby('cohort').mean();m,lo,hi=ci(cohortmeans);co.append(dict(method=method,metric=metric,mean=m,low=lo,high=hi,n_cohorts=5))
 pd.DataFrame(co).to_csv(V/'cohort_intervals.csv',index=False)
 variance=pd.read_csv(V/'learning/variance.csv');assert len(variance)==54;vr=[]
 for method in ['cheap9','direct_reactive']:
  for metric in ['balanced_accuracy','unseen_balanced_accuracy']:
   x=variance[variance.method==method];grand=x[metric].mean();total=float(((x[metric]-grand)**2).sum());shares={}
   for factor in ['audit_seed','model_seed','network_seed']:
    ss=float(sum(len(z)*(z[metric].mean()-grand)**2 for _,z in x.groupby(factor)));shares[factor]=ss/total if total else 0.
   vr.append(dict(method=method,metric=metric,total_sum_squares=total,**shares,interactions=max(0.,1-sum(shares.values()))))
 pd.DataFrame(vr).to_csv(V/'variance_decomposition.csv',index=False)
 # Repeated jobs: completed work and violations remain beside all costs.
 z=life.groupby(['scenario','method','seed']).agg(completed=('completed_rounds','sum'),acquisition=('acquisition_time','sum'),training=('training_time','sum'),failures=('failures','sum'),exposed=('exposed_rounds','sum'),messages=('acquisition_messages','sum'),paused=('paused','sum'),alarms=('alarm','sum')).reset_index();z.to_csv(V/'lifecycle_summary.csv',index=False);table('revision_lifecycle.tex',[[sc.replace('_',' '),m.replace('_',' '),f'{x.completed.mean():.0f}',f'{x.acquisition.mean():.0f}',f'{x.training.mean():.0f}',f'{x.exposed.mean():.0f}'] for (sc,m),x in z.groupby(['scenario','method'])])
 # Figures use saved measurements only.
 plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
 fig,axes=plt.subplots(1,2,figsize=(9,3.2))
 for m in ['uniform9','normalized9','cheap9','direct_reactive','heuristic8']:
  x=b[b.method==m].groupby('budget').admitted.mean();axes[0].plot(x.index,x.values,marker='o',label=SHORT[m]);x=a[a.method==m];axes[1].scatter(x.acq_time,x.fresh_time,s=12,alpha=.5,label=SHORT[m])
 axes[0].set(xscale='log',xlabel='Certification records (planning charged separately)',ylabel='Admission fraction over 60 contracts');axes[1].set(xlabel='Total acquisition deadline units',ylabel='Fresh mean training deadline');axes[0].legend(fontsize=7);fig.tight_layout();fig.savefig(FIG/'revision_acquisition.pdf');plt.close(fig)
 fig,axes=plt.subplots(1,2,figsize=(9,3.7))
 pp=pd.DataFrame(pf);markers=['o','s','D','^','v','P','X','*','h','<','>']
 for ax,jobs in zip(axes,[0,1]):
  x=pp[(pp.dataset=='femnist')&(pp.regime=='shared_shocks')&(pp.jobs==jobs)&(pp.dimensions==3)]
  for i,(_,r) in enumerate(x.iterrows()):ax.scatter(r.mean_time,r.mean_error,s=30+60*r.bootstrap_frequency,marker=markers[i],label=SHORT[r.method],alpha=.8)
  ax.set(xlabel='Deadline units per job',ylabel='Balanced error',title='Training only' if jobs==0 else 'Acquisition + one training job')
 handles,labels=axes[0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=4,fontsize=8,frameon=False);fig.tight_layout(rect=[0,.2,1,1]);fig.savefig(FIG/'revision_frontiers.pdf');plt.close(fig)
 tcpfile=V/'tcp/summary.csv';tcp=pd.read_csv(tcpfile) if tcpfile.exists() else pd.DataFrame()
 if len(tcp) in [80,100,120]:
  table('revision_tcp.tex',[[case,m,int(x.admitted.sum()),f'{x.audit_wall.mean():.2f}',f'{x.training_wall.mean():.2f}',f'{x.complete_job_seconds.mean():.2f}',f'{x.audit_bytes.mean()/1e6:.1f}',f'{x.training_reset.mean()*1000:.1f}'] for (case,m),x in tcp.groupby(['case','method'])])
 summary=dict(main_runs=len(d),cohort_runs=len(cohorts),matched_runs=len(match),variance_runs=len(variance),main_rounds=int(d['rounds'].sum()),new_learning_rounds=int(d['rounds'].sum()+cohorts['rounds'].sum()+match['rounds'].sum()+variance['rounds'].sum()),contracts=len(l),admissions=a.groupby('method').admitted.sum().to_dict(),logger_reduction_range=[float(l.reduction.min()),float(l.reduction.max())],logger_reduction_mean=float(l.reduction.mean()),cost=cost,paired_learning=paired,matched_resources=matched,cohort_intervals=co,variance=vr,physical_rows=len(tcp),smooth=smooth.groupby('method')[['average_gradient_squared','final_gap','binary_bound','mass_bound']].mean().to_dict())
 (V/'summary.json').write_text(json.dumps(summary,indent=2));print('Revision analyses complete:',len(d),len(cohorts),len(match),len(variance),'physical rows',len(tcp),flush=True)
if __name__=='__main__':run()
