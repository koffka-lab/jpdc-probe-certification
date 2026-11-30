"""Prespecified admission-constrained comparisons; paired uncertainty, all methods retained."""
from confirmation import *
from scipy.stats import beta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT=R/'confirmation';T=ROOT/'manuscript'/'tables';F=ROOT/'figures'
LABEL={'family':'Family replay','direct50':'Direct .50','direct65':'Direct .65','direct80':'Direct .80','minimum':'Minimum risk','reactive':'Reactive','fallback65':'Direct .65 + fallback'}

def lower(k,n):return 0. if k==0 else float(beta.ppf(.05/7,k,n-k+1))
def qtile(x):
    v=x[np.isfinite(x)]
    return (len(v),float(np.quantile(v,.025)),float(np.quantile(v,.975))) if len(v) else (0,np.nan,np.nan)

def main():
    df=pd.concat([pd.read_csv(OUT/'comparisons.csv'),pd.read_csv(OUT/'comparisons_early.csv')],ignore_index=True);assert len(df)==10920
    summaries=[];pairs=[];front=[];allkeys=['regime','mode','nplan','cap']
    for gi,(key,g) in enumerate(df.groupby(allkeys)):
        base=dict(zip(allkeys,key));draw=np.random.default_rng([76000,gi]).integers(0,60,(2000,60));values={}
        for method in METHODS:
            f=g[g.method==method].sort_values('seed');assert len(f)==60
            admitted=f.admitted.to_numpy();cost=f.acquisition.to_numpy();wait=f.wait.to_numpy();k=int(admitted.sum());s=k/60
            A=cost.mean()/s if s else np.nan;d=np.nanmean(wait) if s else np.nan;lo=lower(k,60)
            bs=admitted[draw].mean(1);ba=np.divide(cost[draw].mean(1),bs,out=np.full(2000,np.nan),where=bs>0)
            bd=np.divide(np.nan_to_num(wait[draw]).sum(1),admitted[draw].sum(1),out=np.full(2000,np.nan),where=admitted[draw].sum(1)>0)
            values[method]=(A,d,ba,bd)
            summaries.append(dict(**base,method=method,admitted=k,admission=s,admission_lower=lo,eligible=lo>=.9,
                 mean_acquisition=cost.mean(),cost_per_admission=A,wait=d,mean_plan=f.plan_wait.mean(),mean_first=f.first_wait.mean(),mean_fallback=f.fallback_wait.mean(),
                 mean_retained=f.retained.mean(),mean_audit=f.first_n.mean(),mean_unused=f.unused.mean(),mean_risk=f.risk.mean()))
        for H in [600,6000,60000]:
            eligible=[m for m in METHODS if lower(int(g[g.method==m].admitted.sum()),60)>=.9]
            costs={m:values[m][0]/H+values[m][1] for m in METHODS}
            winner=min(eligible,key=lambda m:costs[m]) if eligible else 'none'
            front.append(dict(**base,H=H,eligible=';'.join(eligible),winner=winner,cost=costs.get(winner,np.nan),
                all_costs=json.dumps({m:float(v) if np.isfinite(v) else None for m,v in costs.items()})))
        for i,m in enumerate(METHODS):
            for other in METHODS[i+1:]:
                A,d,ba,bd=values[m];B,e,bb,be=values[other]
                numerator=ba-bb;denominator=be-bd
                # Crossings are reported only for a higher-acquisition, cheaper-deployment first method.
                valid=np.isfinite(numerator)&np.isfinite(denominator)&(numerator>0)&(denominator>0)
                cross=np.divide(numerator,denominator,out=np.full(2000,np.nan),where=valid)
                n,l,u=qtile(cross);estimate=(A-B)/(e-d) if A>B and e>d else np.nan
                pairs.append(dict(**base,method=m,other=other,quantity='crossing',H=0,estimate=estimate,defined=n,low=l,high=u))
                for H in [600,6000,60000]:
                    diff=numerator/H+bd-be;n,l,u=qtile(diff)
                    pairs.append(dict(**base,method=m,other=other,quantity='cost_difference',H=H,estimate=(A-B)/H+d-e,defined=n,low=l,high=u))
    su=pd.DataFrame(summaries);su.to_csv(OUT/'summary.csv',index=False);pd.DataFrame(pairs).to_csv(OUT/'paired_comparisons.csv',index=False);pd.DataFrame(front).to_csv(OUT/'frontier.csv',index=False)
    diag=df.groupby(allkeys+['method','diagnosis']).size().reset_index(name='contracts');diag.to_csv(OUT/'diagnosis.csv',index=False)
    # Power diagnostics use fixed-size binomial calculations at observed first-stage counts,
    # never as a guarantee under the cost-dependent stopping rule.
    power=[]
    for path in sorted(OUT.glob('contract_*.json')):
        c=json.loads(path.read_text())
        extra=json.loads((OUT/f"early_{c['regime']}_{c['seed']}.json").read_text())['rows']
        for row in c['rows']+extra:
            method=row['method']
            if method in ['reactive','fallback65']:continue
            if row['diagnosis']=='planning_incomplete':
                power.append({k:row[k] for k in ['seed','regime','mode','nplan','cap','method','admitted','diagnosis']}|dict(best_retained_power=np.nan,best_full_retention_power=np.nan,retention_gap=np.nan))
                continue
            design=c['designs'][str(row['nplan'])];risks=np.array(design['evaluation_risk']);cs=row['certificates']
            indices=range(9) if method=='family' else [row['preselected']]
            ps=[];full=[]
            for k,ce in zip(indices,cs):
                def value(n,r):
                    critical=int(binom.ppf(ce['alpha'],n,.15));critical-=bool(binom.cdf(critical,n,.15)>ce['alpha'])
                    return 0. if n==0 else float(binom.cdf(critical,n,r))
                ps.append(value(ce['n'],risks[k]));full.append(value(row['first_n'],risks[k]))
            power.append({k:row[k] for k in ['seed','regime','mode','nplan','cap','method','admitted','diagnosis']}|dict(best_retained_power=max(ps),best_full_retention_power=max(full),retention_gap=max(full)-max(ps)))
    pd.DataFrame(power).to_csv(OUT/'power_diagnostics.csv',index=False)
    # Main tables: independent fixed-sample confirmation and prespecified constrained grid.
    lines=[]
    for regime in REGIMES:
        for method in METHODS:
            x=su[(su.regime==regime)&(su['mode']=='fixed')&(su.method==method)].iloc[0]
            lines.append(f"{'Independent' if regime==REGIMES[0] else 'Shared'} & {LABEL[method]} & {int(x.admitted)}/60 & {x.admission_lower:.3f} & {x.cost_per_admission:,.0f} & {x.wait:.3f} \\\\")
    (T/'confirmation_primary.tex').write_text('\n'.join(lines)+'\n')
    lines=[];fr=pd.DataFrame(front)
    for regime in REGIMES:
        for cap in CAPS:
            for nplan in PLANS:
                x=fr[(fr.regime==regime)&(fr.cap==cap)&(fr.nplan==nplan)&(fr.H==60000)&(fr['mode']=='allocation_firstpass')].iloc[0]
                e=x.eligible.split(';') if x.eligible else []
                winner=x.winner
                lines.append(f"{'Independent' if regime==REGIMES[0] else 'Shared'} & {cap:,} & {nplan:,} & {len(e)} & {LABEL.get(winner,'None')} & {x.cost:.3f} \\\\")
    (T/'confirmation_allocation.tex').write_text('\n'.join(lines)+'\n')
    fig,axs=plt.subplots(1,2,figsize=(10,3.4));Hs=np.geomspace(600,600000,200)
    colors=plt.get_cmap('tab10')
    for ax,regime in zip(axs,REGIMES):
        for i,method in enumerate(METHODS):
            x=su[(su.regime==regime)&(su['mode']=='fixed')&(su.method==method)].iloc[0]
            if x.admitted:
                ax.plot(Hs,x.cost_per_admission/Hs+x.wait,label=LABEL[method],color=colors(i),ls='-' if x.eligible else ':')
        ax.set(xscale='log',yscale='log',xlabel='Assumed usable rounds',ylabel='Waiting cost / completed round',title='Independent modes' if regime==REGIMES[0] else 'Shared modes');ax.axvline(60000,color='grey',alpha=.5,lw=.7)
    axs[1].legend(fontsize=7,ncol=2);fig.tight_layout();fig.savefig(F/'confirmation_frontier.pdf');plt.close(fig)
    result=dict(contracts=120,comparison_rows=len(df),fixed=su[su['mode']=='fixed'].to_dict('records'),
        frontier=fr.to_dict('records'),risk_mc_halfwidth=RISK_HALF,bootstrap_resamples=2000,
        scope='Conditional on modeled regimes and evaluation worlds. Per-setting simultaneous admission bounds; descriptive cost comparisons, no prospective meta-selection guarantee.')
    (OUT/'report.json').write_text(json.dumps(result,indent=2,allow_nan=True));print(su[su['mode']=='fixed'].to_string(index=False),flush=True)

if __name__=='__main__':main()
