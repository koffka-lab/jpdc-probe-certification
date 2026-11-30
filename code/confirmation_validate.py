"""Independent count, cost, stopping, selection and endpoint reconstruction."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import json,hashlib
import numpy as np,pandas as pd
from scipy.stats import beta
from revision_core import ROOT,R,DEAD,NRES,COST,table,fixed_policies,REGIMES
from revision_data import get
from outage_learning import Learner
OUT=R/'confirmation';LOG=OUT/'logs'

def upper(k,n,a):return 1. if n==0 or k==n else float(beta.isf(a,k+1,n-k))
def read(p):
    x=dict(np.load(p));x['deadline']=DEAD[x['action']];return x
def check_certificate(y,c):
    assert len(y)==c['n'] and int(y.sum())==c['k']
    assert abs(upper(c['k'],c['n'],c['alpha'])-c['upper'])<3e-12

def main():
    files=list(OUT.glob('contract_*.json'));assert len(files)==120;records=0;rows=0
    for path in sorted(files):
        c=json.loads(path.read_text());seed=c['seed'];regime=c['regime'];assert 1000<=seed<1060;key=f'{regime}_{seed}';plan=read(LOG/f'{key}_planning.npz');assert len(plan['h'])==9000
        designs={};sources={};truth=dict(np.load(OUT/f'evaluation_{regime}.npz'))
        for nstr,design in c['designs'].items():
            nplan=int(nstr);p,q,_,_=table({k:v[:nplan] for k,v in plan.items()});pols=np.array(design['policies']);rho=np.array(design['rho']);nu=design['nu']
            assert np.allclose(pols.sum(2),1) and (pols>=0).all()
            risk=np.einsum('h,kha,ha->k',p,pols,q);price=np.einsum('h,kha,a->k',p,pols,COST)
            assert np.allclose(risk,design['planning_risk']) and np.allclose(price,design['planning_cost'])
            for method,mult in [('direct50',.5),('direct65',.65),('direct80',.8),('minimum',None)]:
                good=np.flatnonzero(risk<=mult*.15+1e-12) if mult else []
                j=int(min(good,key=lambda k:(price[k],k)) if len(good) else min(range(9),key=lambda k:(risk[k],price[k],k)))
                assert j==design['choices'][method]
            log=read(LOG/f'{key}_p{nplan}_family.npz');stored=np.load(LOG/f'{key}_p{nplan}_thinning.npz');masks=[]
            for k,pol in enumerate(pols):
                prob=nu*pol[log['h'],log['action']]/rho[log['h'],log['action']]
                mask=np.random.default_rng([74003,REGIMES.index(regime),seed,nplan,k]).random(len(log['h']))<prob
                assert np.array_equal(mask,stored[f'k{k}']);masks.append(mask)
            designs[nplan]=(pols,price,masks)
        extra=json.loads((OUT/f'early_{key}.json').read_text())['rows']
        for row in c['rows']+extra:
            nplan=row['nplan'];method=row['method'];mode=row['mode'];cap=row['cap'];source='direct65' if method=='fallback65' else method
            if mode!='fixed' and method!='reactive':
                pn=0;paid=0.
                while pn<nplan and cap-paid>=4:
                    paid+=float(plan['deadline'][pn]);pn+=1
                assert paid==row['plan_wait']
                if pn<nplan:
                    assert row['diagnosis']=='planning_incomplete' and row['planning_n']==pn
                    assert not row['admitted'] and row['selected']==-1 and row['preselected']==-1
                    assert row['certificates']==[] and row['acquisition']==paid and row['unused']==cap-paid
                    assert all(row[k]==0 for k in ['first_n','fallback_n','first_wait','fallback_wait','retained','failures'])
                    assert row['risk'] is None and row['wait'] is None
                    rows+=1;continue
            file=LOG/f"{key}_{'fixed' if mode=='fixed' else 'allocation'}_reactive.npz" if method=='reactive' else LOG/f'{key}_p{nplan}_{source}.npz'
            if file not in sources:sources[file]=read(file)
            log=sources[file];n=row['first_n'];cost=float(log['deadline'][:n].sum());pc=0. if method=='reactive' else float(plan['deadline'][:nplan].sum());cs=row['certificates']
            pols,price,masks=designs[nplan] if method!='reactive' else (None,None,None)
            alpha=.05/(1 if mode=='fixed' else cap//100)/(9 if method=='family' else 2 if method=='fallback65' else 1)
            assert all(abs(x['alpha']-alpha)<1e-15 for x in cs)
            if method=='family':
                for k,ce in enumerate(cs):check_certificate(log['failure'][:n][masks[k][:n]],ce)
                good=[k for k,ce in enumerate(cs) if ce['upper']<=.15];chosen=min(good,key=lambda k:(price[k],k)) if good else -1
                final=cs[chosen] if chosen>=0 else min(cs,key=lambda x:x['upper'])
            else:
                check_certificate(log['failure'][:n],cs[0]);chosen=row['preselected'] if cs[0]['upper']<=.15 else -1;final=cs[0]
            def check_stop(log,n,budget,passed,stage_masks=None):
                assert n%100==0
                costs=np.r_[0.,np.cumsum(log['deadline'][:n])]
                assert all(budget-costs[i]>=400-1e-8 for i in range(0,n,100))
                if mode=='allocation' or not passed:assert budget-costs[n]<400+1e-8
                if mode=='allocation_firstpass' and n>100:
                    ends=np.arange(100,n,100)
                    for mask in stage_masks if stage_masks is not None else [np.ones(len(log['failure']),dtype=bool)]:
                        nn=np.cumsum(mask)[ends-1];kk=np.cumsum(log['failure']&mask)[ends-1]
                        bounds=beta.isf(alpha,kk+1,nn-kk);bounds[(nn==0)|(kk==nn)]=1.
                        assert (bounds>.15).all()
            if mode!='fixed':check_stop(log,n,(cap-pc)/(2 if method=='fallback65' else 1),chosen>=0,masks if method=='family' else None)
            else:assert n==1500
            fbcost=0.
            if method=='fallback65' and not row['first_admitted']:
                fbfile=LOG/f'{key}_p{nplan}_fallback_reactive.npz'
                if fbfile not in sources:sources[fbfile]=read(fbfile)
                fb=sources[fbfile];nn=row['fallback_n'];check_certificate(fb['failure'][:nn],cs[1]);fbcost=float(fb['deadline'][:nn].sum());final=cs[1];chosen=9 if final['upper']<=.15 else -1
                if mode!='fixed':check_stop(fb,nn,cap-pc-cost,chosen>=0)
                else:assert nn==1500
            assert chosen==row['selected'] and row['admitted']==(chosen>=0)
            assert abs(final['upper']-row['upper'])<1e-12
            assert abs(pc-row['plan_wait'])<1e-8 and abs(cost-row['first_wait'])<1e-8 and abs(fbcost-row['fallback_wait'])<1e-8
            assert abs(pc+cost+fbcost-row['acquisition'])<1e-8
            if mode!='fixed':assert row['acquisition']<=cap and abs(cap-row['acquisition']-row['unused'])<1e-8
            if chosen>=0:
                pol=fixed_policies()['reactive'] if chosen==9 else pols[chosen]
                assert abs(float(np.sum(pol*truth['joint']))-row['risk'])<1e-12
                assert abs(float(np.sum(truth['p'][:,None]*pol*DEAD))-row['wait'])<1e-12
            rows+=1
    for p in LOG.glob('*.npz'):
        if 'thinning' in p.name:continue
        x=np.load(p);assert np.array_equal(x['failure'],(x['counts']==0).any(1));records+=len(x['h'])
    assert rows==10920
    # Physical raw count and saved-model replay.
    directory=OUT/'tcp';endpoints=0;acq=0;training=0
    for p in sorted(directory.glob('b*_s*.json')):
        c=json.loads(p.read_text());key=p.stem;log=pd.read_csv(directory/f'audits_{key}.csv');cnt=np.stack(log.counts.map(json.loads));assert np.array_equal(log.failure,(cnt==0).any(1));acq+=len(log)
        data,_=get('har',c['seed'])
        for row in c['rows']:
            method=row['method'];contract=c['contracts'][method];model=np.load(directory/f'model_{key}_{method}.npz');net=Learner(data,c['seed'],False);net.v=model['params'];met,pred,rec=net.evaluate(data['Xt'],data['yt']);assert np.array_equal(pred,model['predictions']);assert abs(met['balanced_accuracy']-row['balanced_accuracy'])<1e-12
            alpha=.05/10 if method=='family' else .025 if method=='fallback65' else .05
            for ce in contract['certificates']:assert abs(upper(ce['k'],ce['n'],alpha)-ce['upper'])<3e-12
            assert contract['admitted']==(contract['upper']<=.15)
            used=log[log.method.isin([method]+([] if method=='reactive' else ['planning']))]
            assert len(used)==row['audit_rounds'] and int((used.bytes_down+used.bytes_up).sum())==row['audit_bytes']
            total=row['initialization_seconds']+contract['acquisition']['wall']+contract['planning_seconds']+contract['design_seconds']+contract['certificate_seconds']+row['train_seconds']+row['evaluation_seconds'];assert abs(total-row['job_seconds'])<1e-9
            if contract['admitted']:
                tr=pd.read_csv(directory/f'rounds_{key}_{method}.csv');cnt=np.stack(tr.counts.map(json.loads));assert len(tr)==120 and np.array_equal(tr.failure,(cnt==0).any(1));assert int((tr.bytes_up+tr.bytes_down).sum())==row['training_bytes'];training+=len(tr)
            else:assert row['training_rounds']==0
            endpoints+=1
    assert endpoints==84
    protocol=ROOT/'CONFIRMATION_PROTOCOL.md';assert hashlib.sha256(protocol.read_bytes()).hexdigest()==(ROOT/'CONFIRMATION_PROTOCOL.sha256').read_text().split()[0]
    report=dict(status='PASS',new_planning_contracts=len(files),comparison_rows=rows,raw_observations=records,physical_endpoints=endpoints,physical_acquisition_rounds=acq,physical_learning_rounds=training,
        scope='Independent raw count, confidence, stopping, selector, cost, receipt and saved-model checks. Not independent full retraining or proof of physical reliability.')
    (OUT/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)

if __name__=='__main__':main()
