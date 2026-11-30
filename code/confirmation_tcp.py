"""Frozen conservative selectors on twelve new controlled CPU/TCP contracts."""
from revision_tcp import System,log_array,stats
from revision_core import *
from confirmation import select,METHODS
from outage_learning import Learner
OUT=R/'confirmation'/'tcp';OUT.mkdir(exist_ok=True)

def run_case(seed,sticky):
    key=f'b{sticky}_s{seed}';path=OUT/f'{key}.json'
    if path.exists():return
    sy=System(seed,.002,32768);audit=Learner(sy.d,seed,False);records=[]
    def acquire(pol,n,phase):
        begin=time.perf_counter();w=worlds(n,np.random.SeedSequence([75001,seed,sticky,phase]),'shared_shocks');rng=np.random.default_rng([75002,seed,sticky,phase]);rows=[]
        for t in range(n):
            row,_=sy.one(audit,w,t,pol,rng,phase);row.update(round=t,phase=phase);rows.append(row)
        rows[0]['acquisition_overhead']=time.perf_counter()-begin-sum(r['total_seconds'] for r in rows)
        return rows
    try:
        planning=acquire(np.full((27,17),1/17),600,1);tick=time.perf_counter();p,q,_,_=table(log_array(planning));pols=np.array([policy_lp(p,q,e)[0] for e in EPS]+[fixed_policies()['reactive']]);choices={}
        for name,mult in [('direct50',.5),('direct65',.65),('direct80',.8),('minimum',None)]:choices[name],risks,prices=select(p,q,pols,mult)
        planning_seconds=time.perf_counter()-tick;records.extend([dict(r,method='planning') for r in planning]);contracts={}
        order=np.random.default_rng([75003,seed,sticky]).permutation(METHODS).tolist()
        for pos,method in enumerate(order):
            phase=10+2*pos;tick=time.perf_counter()
            if method=='family':
                rho,nu=cheap_logger(pols);design=time.perf_counter()-tick;rr=acquire(rho,600,phase);cal=log_array(rr);tick=time.perf_counter()
                ce=[certify_thinned(pol,cal,rho,nu,.05/10,np.random.SeedSequence([75004,seed,sticky,k])) for k,pol in enumerate(pols)]
                good=[k for k,c in enumerate(ce) if c['upper']<=.15];chosen=min(good,key=lambda k:(prices[k],k)) if good else -1
                bound=ce[chosen]['upper'] if chosen>=0 else min(c['upper'] for c in ce);certificate=time.perf_counter()-tick
            else:
                source='direct65' if method=='fallback65' else method;j=9 if method=='reactive' else choices[source];pol=pols[j];design=time.perf_counter()-tick;rr=acquire(pol,600,phase);tick=time.perf_counter();ce=[direct_cert(pol,log_array(rr),.025 if method=='fallback65' else .05)];bound=ce[0]['upper'];chosen=j if bound<=.15 else -1;certificate=time.perf_counter()-tick
                if method=='fallback65' and chosen<0:
                    fb=acquire(pols[9],600,phase+1);tick=time.perf_counter();second=direct_cert(pols[9],log_array(fb),.025);ce.append(second);bound=second['upper'];chosen=9 if bound<=.15 else -1;certificate+=time.perf_counter()-tick;rr+=fb
            c=dict(admitted=chosen>=0,selected=chosen,policy=pols[chosen].tolist() if chosen>=0 else None,upper=bound,certificates=ce,
                   acquisition=stats(([] if method=='reactive' else planning)+rr),planning_seconds=0. if method=='reactive' else planning_seconds,
                   design_seconds=design,certificate_seconds=certificate)
            contracts[method]=c;records.extend([dict(r,method=method) for r in rr])
        rows=[];trainorder=np.random.default_rng([75005,seed,sticky]).permutation(order).tolist()
        for method in trainorder:
            c=contracts[method];net=Learner(sy.d,seed,False);tr=[];start=time.perf_counter()
            if c['admitted']:
                w=worlds(120,np.random.SeedSequence([75006,seed,sticky]),'shared_shocks',sticky=sticky);rng=np.random.default_rng([75007,seed,sticky])
                for t in range(120):
                    row,G=sy.one(net,w,t,np.array(c['policy']),rng,1000);net.v-=1.6*G;row.update(round=t);tr.append(row)
            trainwall=time.perf_counter()-start;tick=time.perf_counter();met,pred,rec=net.evaluate(sy.d['Xt'],sy.d['yt']);ev=time.perf_counter()-tick;s=stats(tr)
            np.savez_compressed(OUT/f'model_{key}_{method}.npz',params=net.v,predictions=pred,class_recalls=rec);pd.DataFrame(tr).to_csv(OUT/f'rounds_{key}_{method}.csv',index=False)
            job=sy.initialization+c['acquisition']['wall']+c['planning_seconds']+c['design_seconds']+c['certificate_seconds']+trainwall+ev
            rows.append(dict(seed=seed,sticky=sticky,method=method,admitted=c['admitted'],selected=c['selected'],upper=c['upper'],failure=float(np.mean([r['failure'] for r in tr])) if tr else None,
                train_seconds=trainwall,job_seconds=job,initialization_seconds=sy.initialization,evaluation_seconds=ev,**met,
                **{'audit_'+k:v for k,v in c['acquisition'].items()},**{'training_'+k:v for k,v in s.items()}))
        pd.DataFrame(records).to_csv(OUT/f'audits_{key}.csv',index=False)
        path.write_text(json.dumps(dict(seed=seed,sticky=sticky,choices=choices,policies=pols.tolist(),planning_risks=risks.tolist(),planning_costs=prices.tolist(),order=order,training_order=trainorder,contracts=contracts,rows=rows),indent=2))
        print('physical',key,[(r['method'],r['admitted'],r['selected']) for r in rows],flush=True)
    finally:sy.close()

def summarize():
    rows=[]
    for p in sorted(OUT.glob('b*_s*.json')):rows.extend(json.loads(p.read_text())['rows'])
    pd.DataFrame(rows).to_csv(OUT/'summary.csv',index=False)

if __name__=='__main__':
    import sys
    if '--analysis' not in sys.argv:
        grid=[(s,b) for s in range(100,106) for b in [1,5]]
        for i in np.random.default_rng(75000).permutation(len(grid)):run_case(*grid[i])
    summarize()
