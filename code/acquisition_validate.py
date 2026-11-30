"""Recount audit outcomes, costs, finite-prefix bounds, and physical endpoints."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import beta
from revision_core import ROOT,R,CON,DEAD,NRES,COST,MASK,worlds,outcome,draw_policy,table,fixed_policies
from revision_data import get
from outage_learning import Learner
S=R/'acquisition'

def cp(k,n,alpha):return 1. if n==0 or k==n else float(beta.isf(alpha,k+1,n-k))
def cert(log,n,alpha,mask=None):
    y=log['failure'][:n]
    if mask is not None:y=y[mask[:n]]
    return cp(int(y.sum()),len(y),alpha),len(y),int(y.sum())
def load(name):return dict(np.load(S/'logs'/f'{name}.npz'))

def audits():
    df=pd.read_csv(S/'comparisons.csv');session=pd.read_csv(S/'sessions.csv');assert len(df)==10800 and len(session)==2160
    cases={(x['regime'],x['seed'],x['K'],x['target']):x for x in json.loads((S/'frozen_choices.json').read_text())};assert len(cases)==540
    total=0
    for (regime,seed,K,eps),f in pd.concat([df.assign(allowance=0.),session]).groupby(['regime','seed','K','target']):
        seed,K=int(seed),int(K);ri=['independent_groups','shared_shocks'].index(regime);base=json.loads((CON/f'{regime}_{seed}_9000.json').read_text());ix={1:[4],3:[0,4,8],9:list(range(9))}[K];pols=np.array(base['methods']['cheap9']['candidates'])[ix];plan=dict(np.load(CON/f'{regime}_{seed}_9000_plan.npz'));p,q,_,_=table(plan);risk=np.einsum('h,kha,ha->k',p,pols,q);price=np.einsum('h,kha,a->k',p,pols,COST);ok=np.flatnonzero(risk<=.8*eps+1e-12);j=int(min(ok,key=lambda k:(price[k],k)) if len(ok) else min(range(K),key=lambda k:(risk[k],price[k],k)));assert j==cases[(regime,seed,K,eps)]['selected'];planwait=plan['deadline'].sum();planscalar=(plan['deadline']+.3*plan['reserves']).sum()
        env=pols.max(0);nu=1/env.sum(1).max();rho=nu*env;rho[:,0]+=1-rho.sum(1);key=f'{regime}_{seed}_k{K}';logs={'family':load(key+'_family'),'selected_direct':load(key+f'_selected_{int(eps*100)}'),'reactive':load(f'{regime}_{seed}_reactive'),'fallback':load(f'{regime}_{seed}_fallback')};truth=np.load(S/f'evaluation_{regime}.npz');masks=[]
        for k in range(K):
            log=logs['family'];pr=nu*pols[k,log['h'],log['action']]/rho[log['h'],log['action']];masks.append(np.random.default_rng([61001,ri,seed,K,k,5]).random(9000)<pr)
        for row in f.itertuples():
            n=int(row.budget);alpha=.05/(5*row.session_renewals);threshold=eps-row.allowance;method=row.method;used=[];chosen=-1;chosenpol=None;pc=0 if method=='reactive' else planwait;ps=0 if method=='reactive' else planscalar
            if method=='family':
                cs=[cert(logs['family'],n,alpha/K,m) for m in masks];good=[k for k,c in enumerate(cs) if c[0]<=threshold]
                if good:chosen=int(min(good,key=lambda k:(price[k],k)));ce=cs[chosen];chosenpol=pols[chosen]
                else:ce=min(cs)
                used=[logs['family']]
            elif method in ['selected_direct','reactive']:
                ce=cert(logs[method],n,alpha);used=[logs[method]]
                if ce[0]<=threshold:chosen=j if method=='selected_direct' else 0;chosenpol=pols[j] if method=='selected_direct' else fixed_policies()['reactive']
            else:
                ce=cert(logs['selected_direct'],n,alpha/2);used=[logs['selected_direct']]
                if ce[0]<=threshold:chosen=j;chosenpol=pols[j]
                else:
                    ce=cert(logs['fallback'],n,alpha/2);used.append(logs['fallback'])
                    if ce[0]<=threshold:chosen=K;chosenpol=fixed_policies()['reactive']
            assert chosen==row.selected and bool(chosen>=0)==row.admitted
            assert abs(ce[0]-row.upper)<2e-12 and ce[1]==row.retained and ce[2]==row.failures
            assert abs(pc+sum(x['deadline'][:n].sum() for x in used)-row.acq_wait)<1e-8
            assert abs(ps+sum((x['deadline'][:n]+.3*x['reserves'][:n]).sum() for x in used)-row.acq_scalar)<1e-8
            assert len(used)*n==row.audit_rounds
            if chosen>=0:
                assert abs(float(np.sum(chosenpol*truth['joint']))-row.eval_risk)<1e-12
                assert abs(float(np.sum(truth['p'][:,None]*chosenpol*DEAD))-row.eval_wait)<1e-12
            total+=1
    return total

def physical():
    directory=S/'tcp';count=0;rounds=0;audits=0
    for path in directory.glob('u*.json'):
        d=json.loads(path.read_text());key=path.stem;log=pd.read_csv(directory/f'audits_{key}.csv');counts=np.stack(log.counts.map(json.loads));assert np.array_equal(log.failure,(counts==0).any(1));assert np.array_equal(log.received,counts.sum(1));audits+=len(log);data,_=get('har',d['seed'])
        for row in d['rows']:
            m=row['method'];c=d['contracts'][m];model=np.load(directory/f'model_{key}_{m}.npz');net=Learner(data,d['seed'],False);net.v=model['params'];met,pred,rec=net.evaluate(data['Xt'],data['yt']);assert np.array_equal(pred,model['predictions']);assert abs(met['balanced_accuracy']-row['balanced_accuracy'])<1e-12
            for i,ce in enumerate(c['certificates']):
                alpha=.05/10 if m=='family' else .025 if m=='selected_fallback' else .05
                assert abs(cp(ce['k'],ce['n'],alpha)-ce['upper'])<2e-12
            assert c['admitted']==(c['upper']<=.15)
            used=log[log.method.isin([m]+([] if m=='reactive' else ['planning']))]
            assert len(used)==row['audit_rounds'];assert int((used.bytes_down+used.bytes_up).sum())==row['audit_bytes']
            assert abs(row['job_seconds']-(row['initialization_seconds']+c['acquisition']['wall']+c['planning_seconds']+c['design_seconds']+c['certificate_seconds']+row['train_seconds']+row['evaluation_seconds']))<1e-9
            if c['admitted']:
                f=pd.read_csv(directory/f'rounds_{key}_{m}.csv');cnt=np.stack(f.counts.map(json.loads));assert len(f)==120 and np.array_equal(f.failure,(cnt==0).any(1));assert np.array_equal(f.wasted,f.canceled_computed+f.late_uploaded);assert int((f.bytes_up+f.bytes_down).sum())==row['training_bytes'];rounds+=len(f)
            else:assert row['training_rounds']==0
            count+=1
    assert count==160,count
    scaling=pd.read_csv(directory/'scaling.csv');assert len(scaling)==30 and set(scaling.workers)=={9,18,36};scale_rounds=0
    for f in directory.glob('scale_rounds_*.csv'):
        x=pd.read_csv(f);assert len(x)==600;cnt=np.stack(x.counts.map(json.loads));assert np.array_equal(x.failure,(cnt==0).any(1));scale_rounds+=len(x)
    assert scale_rounds==42000
    model=pd.read_csv(S/'model_transfer/summary.csv');assert len(model)==20 and model['rounds'].sum()==20000
    for f in (S/'model_transfer').glob('s[0-9]*.csv'):
        x=pd.read_csv(f);assert len(x)==1000;cnt=np.stack(x.counts.map(json.loads));assert np.array_equal(x.failure,(cnt==0).any(1))
    return dict(endpoints=count,acquisition_rounds=audits,learning_rounds=rounds,scaling_rounds=scale_rounds,model_transfer_rounds=20000)

def main():
    # Structural receipt checks cover every new simulated audit record.
    files=list((S/'logs').glob('*.npz'));records=0
    for f in files:
        x=np.load(f);assert len(x['h'])==9000;assert np.array_equal(x['failure'],(x['counts']==0).any(1));assert np.array_equal(x['deadline'],DEAD[x['action']]);assert np.array_equal(x['reserves'],NRES[x['action']]);records+=9000
    checked=audits();
    margin=pd.read_csv(S/'margin_sensitivity.csv');assert len(margin)==1200;choices={}
    for row in margin.itertuples():
        key=(row.regime,row.seed,row.multiplier)
        if key not in choices:
            base=json.loads((CON/f'{row.regime}_{row.seed}_9000.json').read_text());pols=np.array(base['methods']['cheap9']['candidates']);plan=dict(np.load(CON/f'{row.regime}_{row.seed}_9000_plan.npz'));p,q,_,_=table(plan);risk=np.einsum('h,kha,ha->k',p,pols,q);price=np.einsum('h,kha,a->k',p,pols,COST);good=np.flatnonzero(risk<=row.multiplier*.15+1e-12);choices[key]=int(min(good,key=lambda k:(price[k],k)) if len(good) else min(range(9),key=lambda k:(risk[k],price[k],k)))
        assert choices[key]==row.preselected
        mi=[.5,.65,.8,0.].index(row.multiplier);log=load(f'margin_{row.regime}_{row.seed}_{mi}');ce=cert(log,int(row.budget),.05/5);assert abs(ce[0]-row.upper)<2e-12 and ce[1]==row.retained and ce[2]==row.failures;assert row.admitted==(ce[0]<=.15)
    phy=physical();transfer=pd.read_csv(S/'transfer.csv');assert len(transfer)==120;power=pd.read_csv(S/'admission_power.csv');assert len(power)==126 and power.absolute_error.max()<.015
    result=dict(status='PASS',audit_design_rows=checked,simulated_audit_files=len(files),simulated_audit_records=records,physical=phy,transfer_paths=120,transfer_rounds=720000,power_cells=126,scope='Independent raw-count/cost/bound reconstruction and physical endpoint replay; no independent retraining or proof of physical audit-law transfer.')
    (S/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
if __name__=='__main__':main()
