"""Factor-separated TCP comparison and persistent competing-workload diagnostic.
Single host; bounds are nominal. No independent physical-host claim.
"""
from revision_tcp import System,log_array,stats
from acquisition_decision import freeze
from revision_core import *
from outage_learning import Learner
import multiprocessing as mp
import socket
from concurrent.futures import ThreadPoolExecutor
OUT=R/'acquisition'/'tcp';OUT.mkdir(exist_ok=True)
NPLAN=600;NCAL=600;NTRAIN=120

def physical(seed,unit,padding,sticky):
    name=f'u{int(unit*1000)}_p{padding}_b{sticky}_s{seed}';path=OUT/(name+'.json')
    if path.exists():return
    system=System(seed,unit,padding);audit=Learner(system.d,seed,False);records=[];idx=int(unit*1000)+padding+100*sticky
    def acquire(pol,n,phase):
        start=time.perf_counter();w=worlds(n,np.random.SeedSequence([62001,seed,idx,phase]),'shared_shocks');rng=np.random.default_rng([62002,seed,idx,phase]);rows=[]
        for t in range(n):
            row,_=system.one(audit,w,t,pol,rng,phase);row.update(round=t,phase=phase);rows.append(row)
        rows[0]['acquisition_overhead']=time.perf_counter()-start-sum(r['total_seconds'] for r in rows)
        return rows
    try:
        planning=acquire(np.full((27,17),1/17),NPLAN,1);tick=time.perf_counter();p,q,_,_=table(log_array(planning));pols=[policy_lp(p,q,e)[0] for e in EPS]+[fixed_policies()['reactive']];j,risks,prices=freeze(p,q,np.array(pols),.15);plan_seconds=time.perf_counter()-tick;records.extend([dict(r,method='planning') for r in planning]);contracts={};order=np.random.default_rng([62003,seed,idx]).permutation(['family','selected_direct','reactive','selected_fallback']).tolist()
        for pos,method in enumerate(order):
            tick=time.perf_counter();phase=10+pos*2
            if method=='family':
                rho,nu=cheap_logger(pols);design=time.perf_counter()-tick;rr=acquire(rho,NCAL,phase);cal=log_array(rr);tick=time.perf_counter();ce=[certify_thinned(pol,cal,rho,nu,.05/len(pols),np.random.SeedSequence([62004,seed,idx,k])) for k,pol in enumerate(pols)];good=[k for k,x in enumerate(ce) if x['upper']<=.15];chosen=min(good,key=lambda k:prices[k]) if good else None;selected=pols[chosen] if chosen is not None else None;bound=min(x['upper'] for x in ce) if chosen is None else ce[chosen]['upper'];certtime=time.perf_counter()-tick
            else:
                pol=fixed_policies()['reactive'] if method=='reactive' else pols[j];design=time.perf_counter()-tick;rr=acquire(pol,NCAL,phase);tick=time.perf_counter();first=direct_cert(pol,log_array(rr),.025 if method=='selected_fallback' else .05);ce=[first];chosen=j if method!='reactive' else len(pols)-1;selected=pol if first['upper']<=.15 else None;bound=first['upper'];certtime=time.perf_counter()-tick
                if selected is None and method=='selected_fallback':
                    fb=acquire(fixed_policies()['reactive'],NCAL,phase+1);tick=time.perf_counter();second=direct_cert(fixed_policies()['reactive'],log_array(fb),.025);certtime+=time.perf_counter()-tick;ce.append(second);rr+=fb;bound=second['upper'];chosen=len(pols)-1;selected=fixed_policies()['reactive'] if bound<=.15 else None
            usedplan=[] if method=='reactive' else planning
            contracts[method]=dict(admitted=selected is not None,policy=None if selected is None else selected.tolist(),selected=-1 if selected is None else int(chosen),upper=bound,certificates=ce,acquisition=stats(usedplan+rr),planning_seconds=0. if method=='reactive' else plan_seconds,design_seconds=design,certificate_seconds=certtime)
            records.extend([dict(r,method=method) for r in rr])
        summaries=[];trainorder=np.random.default_rng([62005,seed,idx]).permutation(order).tolist()
        for method in trainorder:
            c=contracts[method];net=Learner(system.d,seed,False);rows=[];start=time.perf_counter()
            if c['admitted']:
                w=worlds(NTRAIN,np.random.SeedSequence([62006,seed,idx]),'shared_shocks',sticky=sticky);rng=np.random.default_rng([62007,seed,idx])
                for t in range(NTRAIN):
                    row,G=system.one(net,w,t,np.array(c['policy']),rng,1000);net.v-=1.6*G;row.update(round=t);rows.append(row)
            trainwall=time.perf_counter()-start;tick=time.perf_counter();met,pred,rec=net.evaluate(system.d['Xt'],system.d['yt']);evalwall=time.perf_counter()-tick;s=stats(rows);job=system.initialization+c['acquisition']['wall']+c['planning_seconds']+c['design_seconds']+c['certificate_seconds']+trainwall+evalwall
            np.savez_compressed(OUT/f'model_{name}_{method}.npz',params=net.v,predictions=pred,class_recalls=rec);pd.DataFrame(rows).to_csv(OUT/f'rounds_{name}_{method}.csv',index=False)
            summaries.append(dict(case=name,seed=seed,unit=unit,padding=padding,sticky=sticky,method=method,admitted=c['admitted'],selected=c['selected'],upper=c['upper'],failure=float(np.mean([r['failure'] for r in rows])) if rows else None,train_seconds=trainwall,job_seconds=job,initialization_seconds=system.initialization,evaluation_seconds=evalwall,**met,**{'audit_'+k:v for k,v in c['acquisition'].items()},**{'training_'+k:v for k,v in s.items()}))
        pd.DataFrame(records).to_csv(OUT/f'audits_{name}.csv',index=False);path.write_text(json.dumps(dict(seed=seed,unit=unit,padding=padding,sticky=sticky,preselected=j,planning_risks=risks.tolist(),planning_costs=prices.tolist(),policies=[x.tolist() for x in pols],order=order,training_order=trainorder,contracts=contracts,rows=summaries),indent=2));print('factorial',name,[(r['method'],r['admitted']) for r in summaries],flush=True)
    finally:system.close()

def interferer(stop):
    """Independent continuous CPU and socket traffic, never reset between rounds."""
    left,right=socket.socketpair();payload=bytes(8192);a=np.random.default_rng(42).normal(size=(192,192));b=a.copy()
    while not stop.is_set():
        np.dot(a,b);left.sendall(payload);remaining=len(payload)
        while remaining:remaining-=len(right.recv(remaining))
    left.close();right.close()

def scaling(seed,jobs,load):
    name=f'j{jobs}_l{load}_s{seed}';path=OUT/f'scale_{name}.json'
    if path.exists():return
    systems=[System(seed+k, .002,32768) for k in range(jobs)];ctx=mp.get_context('fork');stop=ctx.Event();bg=ctx.Process(target=interferer,args=(stop,)) if load else None
    if bg:bg.start()
    def job(k):
        sy=systems[k];net=Learner(sy.d,seed+k,False);pol=fixed_policies()['reactive'];rows=[]
        for phase,sticky,train in [(2000,1,False),(2001,5,True)]:
            w=worlds(300,np.random.SeedSequence([62010,seed,k,phase]),'shared_shocks',sticky=sticky);rng=np.random.default_rng([62011,seed,k,phase])
            for t in range(300):
                r,G=sy.one(net,w,t,pol,rng,phase)
                if train:net.v-=1.6*G
                r.update(round=t,phase=phase,job=k);rows.append(r)
        pd.DataFrame(rows).to_csv(OUT/f'scale_rounds_{name}_j{k}.csv',index=False)
        return dict(job=k,**stats(rows),audit_failure=float(np.mean([r['failure'] for r in rows[:300]])),deployment_failure=float(np.mean([r['failure'] for r in rows[300:]])))
    try:
        start=time.perf_counter()
        with ThreadPoolExecutor(max_workers=jobs) as ex:rr=list(ex.map(job,range(jobs)))
        wall=time.perf_counter()-start;path.write_text(json.dumps(dict(seed=seed,jobs=jobs,workers=9*jobs,load=load,elapsed=wall,rounds=jobs*600,throughput=jobs*600/wall,rows=rr),indent=2));print('scaling',name,round(wall,2),flush=True)
    finally:
        if bg:stop.set();bg.join(10);assert not bg.is_alive()
        for sy in systems:sy.close()

def summarize():
    rr=[];sc=[]
    for f in OUT.glob('u*.json'):rr+=json.loads(f.read_text())['rows']
    for f in OUT.glob('scale_j*.json'):
        d=json.loads(f.read_text());rows=d.pop('rows');d.update(audit_failure=np.mean([r['audit_failure'] for r in rows]),deployment_failure=np.mean([r['deployment_failure'] for r in rows]),decision_us=1e6*sum(r['decision'] for r in rows)/(d['rounds']),reset_ms=1e3*sum(r['reset'] for r in rows)/d['rounds']);sc.append(d)
    pd.DataFrame(rr).to_csv(OUT/'summary.csv',index=False);pd.DataFrame(sc).to_csv(OUT/'scaling.csv',index=False)

if __name__=='__main__':
    import sys
    if '--analysis' in sys.argv:summarize()
    else:
        grid=[(s,u,p,b) for s in range(5) for u in [.002,.006] for p in [0,32768] for b in [1,5]]
        for i in np.random.default_rng(62000).permutation(len(grid)):physical(*grid[i])
        for s in range(5):
            for jobs,load in [(1,0),(1,1),(2,0),(2,1),(4,0),(4,1)]:scaling(s,jobs,load)
        summarize()
