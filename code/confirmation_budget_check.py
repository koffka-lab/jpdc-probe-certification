"""Planning-cap regression and deliberately adverse synthetic failure-path checks.

Fixtures test implementation only and are never mixed with empirical contracts.
"""
from pathlib import Path
import json,tempfile
from unittest.mock import patch
import numpy as np
import confirmation as c
import confirmation_early as early


def failure_fixture(caps):
    with tempfile.TemporaryDirectory(prefix='jpdc_budget_') as tmp:
        out=Path(tmp);logs=out/'logs';logs.mkdir()
        regime=c.REGIMES[0]
        np.savez(out/f'evaluation_{regime}.npz',p=np.ones(27)/27,joint=np.zeros((27,17)))
        lengths=[]
        def fake_log(n,*args):
            return dict(h=np.zeros(n,dtype=int),action=np.full(n,2,dtype=int),
                failure=np.zeros(n,dtype=bool),counts=np.ones((n,3),dtype=int),
                deadline=np.full(n,4.),reserves=np.zeros(n,dtype=int))
        def fit(log):
            lengths.append(len(log['h']))
            return np.ones(27)/27,np.zeros((27,17)),None,None
        with patch.multiple(c,OUT=out,LOG=logs,PLANS=[3600],CAPS=caps,log_details=fake_log,
                            table=fit,policy_lp=lambda *args:(np.full((27,17),1/17),None)):
            c.execute(99999,regime)
            contract=json.loads((out/f'contract_{regime}_99999.json').read_text())
            failed=[r for r in contract['rows'] if r['diagnosis']=='planning_incomplete']
            assert len(failed)==6
            for r in failed:
                assert r['planning_n']==3000 and r['acquisition']==12000 and r['unused']==0
                assert not r['admitted'] and r['selected']==r['preselected']==-1
                assert r['first_n']==r['fallback_n']==0 and r['first_wait']==r['fallback_wait']==0
                assert r['certificates']==[] and r['risk'] is None and r['wait'] is None
            assert lengths==([3600,9000] if 30000 in caps else [9000])
            if 30000 not in caps:
                assert '3600' not in contract['designs']
                assert not list(logs.glob('*p3600*'))
            assert any(r['method']=='reactive' and r['cap']==12000 and r['admitted'] for r in contract['rows'])
            with patch.multiple(early,OUT=out,LOG=logs):early.run()
            replay=json.loads((out/f'early_{regime}_99999.json').read_text())['rows']
            for r in replay:
                if r['diagnosis']=='planning_incomplete':
                    expected=next(x for x in failed if x['method']==r['method']).copy()
                    expected['mode']='allocation_firstpass';assert r==expected
                assert r['acquisition']<=r['cap']
            return len(failed),len(replay)


def main():
    # Conservative launch depends only on remaining funds, never the next cost.
    class ForbiddenSuffix:
        def __len__(self):return 10
        def __getitem__(self,i):
            assert i<2,'read an unacquired suffix'
            return 1.
    assert c.bounded_planning({'deadline':ForbiddenSuffix()},10,5)==(2,2.,False)
    assert c.bounded_planning({'deadline':np.array([4.,4.])},2,8)==(2,8.,True)
    assert c.bounded_planning({'deadline':np.array([4.])},1,3)==(0,0.,False)
    assert c.bounded_planning({'deadline':np.ones(3600)*4},3600,12000)==(3000,12000.,False)
    fixtures=[failure_fixture([12000]),failure_fixture([12000,30000])]
    contracts=0;guards=0;rows=0;costs=[]
    for path in sorted(c.OUT.glob('contract_*.json')):
        data=json.loads(path.read_text());key=f"{data['regime']}_{data['seed']}"
        plan=c.load_log(c.LOG/f'{key}_planning.npz');contracts+=1
        for nplan in c.PLANS:
            for cap in c.CAPS:
                pn,paid,complete=c.bounded_planning(plan,nplan,cap)
                assert complete and pn==nplan
                assert paid==float(plan['deadline'][:nplan].sum());guards+=1
                if nplan==3600:costs.append(paid)
        extra=json.loads((c.OUT/f'early_{key}.json').read_text())['rows']
        for row in data['rows']+extra:
            if row['mode']!='fixed':
                paid=0. if row['method']=='reactive' else c.bounded_planning(plan,row['nplan'],row['cap'])[1]
                assert paid==row['plan_wait'] and row['acquisition']<=row['cap']
            rows+=1
    assert contracts==120 and guards==720 and rows==10920
    report=dict(status='PASS',synthetic_failure_paths=len(fixtures),synthetic_failed_workflows=sum(x[0] for x in fixtures),
        new_empirical_contracts=0,published_contracts=contracts,planning_guard_checks=guards,comparison_rows_checked=rows,
        observed_planning_rejections=0,planning_3600_cost_range=[min(costs),max(costs)],
        scope='Adverse synthetic paths, no suffix read or fit after incomplete planning, no audit or fallback after planning rejection; all recorded planning prefixes unchanged.')
    (c.OUT/'planning_budget_verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))

if __name__=='__main__':main()
