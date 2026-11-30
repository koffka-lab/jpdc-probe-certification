"""Summarize all twelve physical contracts and paired complete-attempt costs."""
from confirmation_analysis import *

def main():
    df=pd.read_csv(OUT/'tcp/summary.csv');assert len(df)==84;summary=[];lines=[];pairs=[]
    for method in METHODS:
        f=df[df.method==method].sort_values(['seed','sticky']);s=f.admitted.mean()
        x=dict(method=method,admitted=int(f.admitted.sum()),attempts=len(f),mean_attempt_seconds=float(f.job_seconds.mean()),
               cost_per_admission=float(f.job_seconds.mean()/s) if s else None,selected_reactive=int((f.selected==9).sum()),selected_learned=int(((f.selected>=0)&(f.selected<9)).sum()))
        summary.append(x);lines.append(f"{LABEL[method]} & {x['admitted']}/12 & {x['mean_attempt_seconds']:.2f} & {x['cost_per_admission']:.2f} & {x['selected_learned']} \\\\") if s else lines.append(f"{LABEL[method]} & 0/12 & {x['mean_attempt_seconds']:.2f} & -- & 0 \\\\")
        # Preserve pairs by physical contract, resampling six seeds with both persistence conditions together.
        react=df[df.method=='reactive'].sort_values(['seed','sticky']);diff=(f.job_seconds.to_numpy()-react.job_seconds.to_numpy()).reshape(6,2).mean(1)
        draw=np.random.default_rng([76001,METHODS.index(method)]).integers(0,6,(2000,6));b=diff[draw].mean(1)
        pairs.append(dict(method=method,quantity='attempt_seconds_minus_reactive',difference=float(diff.mean()),low=float(np.quantile(b,.025)),high=float(np.quantile(b,.975)),scope='Descriptive six-seed paired bootstrap, including both block conditions. Failed attempts do not complete work.'))
    (T/'confirmation_physical.tex').write_text('\n'.join(lines)+'\n')
    pd.DataFrame(summary).to_csv(OUT/'tcp/method_summary.csv',index=False);pd.DataFrame(pairs).to_csv(OUT/'tcp/paired_costs.csv',index=False)
    report=dict(contracts=12,attempts=84,admissions=int(df.admitted.sum()),learning_rounds=int(df.training_rounds.sum()),methods=summary)
    (OUT/'tcp/report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)

if __name__=='__main__':main()
