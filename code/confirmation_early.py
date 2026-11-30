"""Explicit additional replay: first passing protected checkpoint under the frozen caps."""
from confirmation import *

def first_pass(log,maxn,alpha,masks=None,prices=None):
    # Reuse allocated error at every possible checkpoint, including unvisited ones.
    last=None
    for n in range(100,maxn+1,100):
        cs=[cert(log['failure'],n,alpha,m) for m in masks] if masks is not None else [cert(log['failure'],n,alpha)]
        good=[k for k,c in enumerate(cs) if c['upper']<=.15]
        chosen=min(good,key=lambda k:(prices[k],k)) if masks is not None and good else 0 if good else -1
        last=(n,chosen,cs)
        if chosen>=0:return last
    if last is None:last=(0,-1,[cert(log['failure'],0,alpha,m) for m in masks] if masks is not None else [cert(log['failure'],0,alpha)])
    return last

def run():
    allrows=[]
    for path in sorted(OUT.glob('contract_*.json')):
        c=json.loads(path.read_text());key=f"{c['regime']}_{c['seed']}";truth=dict(np.load(OUT/f"evaluation_{c['regime']}.npz"));react=fixed_policies()['reactive'];rr,rw=evals(np.array([react]),truth);cache={};rows=[]
        def load(file):
            if file not in cache:cache[file]=load_log(LOG/file)
            return cache[file]
        for old in c['rows']:
            if old['mode']!='allocation':continue
            row=old.copy();method=row['method'];nplan=row['nplan'];source='direct65' if method=='fallback65' else method;alpha=row['alpha']
            if row['diagnosis']=='planning_incomplete':
                row['mode']='allocation_firstpass';rows.append(row);continue
            if method=='reactive':prices=None;tr=tw=None
            else:
                design=c['designs'][str(nplan)];prices=np.array(design['planning_cost']);tr=np.array(design['evaluation_risk']);tw=np.array(design['evaluation_wait'])
            log=load(f'{key}_allocation_reactive.npz' if method=='reactive' else f'{key}_p{nplan}_{source}.npz')
            masks=None
            if method=='family':
                m=np.load(LOG/f'{key}_p{nplan}_thinning.npz');masks=[m[f'k{k}'] for k in range(9)]
            n,chosen,cs=first_pass(log,old['first_n'],alpha,masks,prices)
            if method!='family' and chosen>=0:chosen=row['preselected']
            final=cs[chosen] if method=='family' and chosen>=0 else min(cs,key=lambda x:x['upper'])
            first_admitted=chosen>=0;cost=float(log['deadline'][:n].sum());fbcost=0.;fbn=0
            if method=='fallback65' and chosen<0:
                fb=load(f'{key}_p{nplan}_fallback_reactive.npz');fbn,k,ce=first_pass(fb,old['fallback_n'],alpha);cs+=ce;final=ce[0];fbcost=float(fb['deadline'][:fbn].sum());chosen=9 if k>=0 else -1
            admitted=chosen>=0;pr=row['preselected_risk']
            diagnosis='admitted' if admitted else 'excessive_risk' if pr-RISK_HALF>.15 else 'within_target_not_admitted' if pr+RISK_HALF<=.15 else 'risk_unresolved'
            row.update(mode='allocation_firstpass',first_n=n,fallback_n=fbn,first_wait=cost,fallback_wait=fbcost,acquisition=row['plan_wait']+cost+fbcost,
                admitted=admitted,selected=chosen,first_admitted=first_admitted,certificates=cs,upper=final['upper'],retained=final['n'],failures=final['k'],
                risk=float(rr[0] if chosen==9 else tr[chosen]) if admitted else None,wait=float(rw[0] if chosen==9 else tw[chosen]) if admitted else None,diagnosis=diagnosis)
            row['unused']=row['cap']-row['acquisition'];rows.append(row)
        (OUT/f'early_{key}.json').write_text(json.dumps(dict(seed=c['seed'],regime=c['regime'],rows=rows),indent=2))
        for r in rows:r=r.copy();r.pop('certificates');allrows.append(r)
    pd.DataFrame(allrows).to_csv(OUT/'comparisons_early.csv',index=False)
    print('protected first-pass rows',len(allrows),flush=True)

if __name__=='__main__':run()
