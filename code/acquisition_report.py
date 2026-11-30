"""Deterministic tables/figures from retained acquisition outcomes."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import json,numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];S=ROOT/'results/acquisition';T=ROOT/'manuscript/tables';F=ROOT/'figures'
LABEL={'family':'Family replay','selected_direct':'Planning-selected direct','reactive':'Direct reactive','selected_fallback':'Selected plus fallback'}
METHODS=['family','selected_direct','selected_fallback','reactive']
def fmt(x,d=0):return '--' if not np.isfinite(x) else f'{x:,.{d}f}'
def run():
    data=pd.read_csv(S/'comparisons.csv');summary=pd.read_csv(S/'summary.csv');rows=[]
    for regime in ['independent_groups','shared_shocks']:
        for n in [1500,9000]:
            for m in METHODS:
                g=data[(data.regime==regime)&(data.K==9)&(data.target==.15)&(data.budget==n)&(data.method==m)];s=g.admitted.mean();a=g.acq_wait.mean();d=g.loc[g.admitted,'eval_wait'].mean()
                rows.append(f"{'Independent' if regime=='independent_groups' else 'Shared'} & {n:,} & {LABEL[m]} & {g.admitted.sum()}/30 & {fmt(a)} & {fmt(a/s if s else np.nan)} & {fmt(d,3)} \\\\")
    (T/'acquisition_admission.tex').write_text('\n'.join(rows)+'\n')
    margin=pd.read_csv(S/'margin_summary.csv');rows=[]
    for regime in ['independent_groups','shared_shocks']:
        for method in ['margin_0.5','margin_0.65','margin_0.8','minimum_risk']:
            for n in [1500,9000]:
                r=margin[(margin.regime==regime)&(margin.method==method)&(margin.budget==n)].iloc[0];name={'margin_0.5':'.50 target','margin_0.65':'.65 target','margin_0.8':'.80 target','minimum_risk':'Minimum risk'}[method]
                rows.append(f"{'Independent' if regime=='independent_groups' else 'Shared'} & {name} & {n:,} & {int(round(r.admission*30))}/30 & {fmt(r.cost_per_admission)} & {fmt(r.admitted_wait,3)} \\\\")
    (T/'acquisition_margins.tex').write_text('\n'.join(rows)+'\n')
    tcp=pd.read_csv(S/'tcp/summary.csv');rows=[]
    for (unit,padding,block),g in tcp.groupby(['unit','padding','sticky']):
        for method in METHODS:
            f=g[g.method==method]
            rows.append(f"{int(unit*1000)}/{padding//1024}/{block} & {LABEL[method]} & {f.admitted.sum()}/5 & {f.audit_wall.mean():.2f} & {f.job_seconds.mean():.2f} & {fmt(f.loc[f.admitted,'failure'].mean(),3)} \\\\")
    (T/'acquisition_tcp.tex').write_text('\n'.join(rows)+'\n')
    scaling=pd.read_csv(S/'tcp/scaling.csv');rows=[]
    for (workers,load),g in scaling.groupby(['workers','load']):
        rows.append(f"{workers} & {load} & {g.throughput.mean():.1f} & {g.decision_us.mean():.1f} & {g.reset_ms.mean():.2f} & {g.audit_failure.mean():.3f} & {g.deployment_failure.mean():.3f} \\\\")
    (T/'acquisition_scaling.tex').write_text('\n'.join(rows)+'\n')
    mt=pd.read_csv(S/'model_transfer/summary.csv');rows=[];effects=[]
    for block in [1,5]:
        fixed=mt[(mt.block==block)&(~mt.evolve)].sort_values('seed');evolving=mt[(mt.block==block)&mt.evolve].sort_values('seed');diff=evolving.failure.to_numpy()-fixed.failure.to_numpy();half=2.7764451051977987*np.std(diff,ddof=1)/np.sqrt(5);effects.append(dict(block=block,fixed=float(fixed.failure.mean()),evolving=float(evolving.failure.mean()),difference=float(diff.mean()),low=float(diff.mean()-half),high=float(diff.mean()+half)))
        rows.append(f"{block} & {fixed.failure.mean():.3f} & {evolving.failure.mean():.3f} & {diff.mean():.3f} [{diff.mean()-half:.3f}, {diff.mean()+half:.3f}] \\\\")
    (T/'acquisition_model_transfer.tex').write_text('\n'.join(rows)+'\n');pd.DataFrame(effects).to_csv(S/'model_transfer/effects.csv',index=False)
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
    fig,axs=plt.subplots(2,2,figsize=(10,6.3));colors={'family':'#176b87','selected_direct':'#a13e35','selected_fallback':'#7b5a94','reactive':'#327944'}
    for col,regime in enumerate(['independent_groups','shared_shocks']):
        for m in METHODS:
            g=summary[(summary.regime==regime)&(summary.K==9)&(summary.target==.15)&(summary.method==m)].sort_values('budget');axs[0,col].plot(g.budget,g.admission,'o-',label=LABEL[m],c=colors[m],lw=1.5,ms=4)
            z=g[g.budget==1500].iloc[0]
            if z.admission>0:
                H=np.geomspace(600,60000,100);axs[1,col].plot(H,z.cost_per_admission/H+z.admitted_wait,c=colors[m],lw=1.5)
        axs[0,col].set(xscale='log',ylim=(-.03,1.03),xlabel='Calibration observations per stage',ylabel='Admission fraction',title='Independent group modes' if col==0 else 'Shared group modes');axs[1,col].set(xscale='log',yscale='log',xlabel='Assumed valid deployment rounds H',ylabel='Waiting cost per completed round');axs[0,col].grid(alpha=.18);axs[1,col].grid(alpha=.18)
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.5,-.005));fig.tight_layout(rect=(0,.065,1,1));fig.savefig(F/'acquisition_decision.pdf',bbox_inches='tight');plt.close(fig)
    # Compact counts used by manuscript and response generation.
    report=dict(simulation_rows=len(data),primary_admissions={r:{m:int(data[(data.regime==r)&(data.K==9)&(data.target==.15)&(data.budget==1500)&(data.method==m)].admitted.sum()) for m in METHODS} for r in ['independent_groups','shared_shocks']},physical_contracts=int(tcp['case'].nunique()),physical_attempts=len(tcp),physical_admissions=int(tcp.admitted.sum()),physical_training_rounds=int(tcp.training_rounds.sum()),physical_by_method=tcp.groupby('method').agg(admissions=('admitted','sum'),audit_seconds=('audit_wall','mean'),job_seconds=('job_seconds','mean'),training_seconds=('train_seconds','mean')).to_dict('index'),scaling_rounds=int(scaling['rounds'].sum()),model_transfer_rounds=int(mt['rounds'].sum()),model_transfer_effects=effects)
    (S/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
if __name__=='__main__':run()
