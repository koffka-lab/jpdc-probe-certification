"""Analytic evaluator for the inherited outage law; never imported by the controller.
Enumerate modes, gateway/backend states and early-missing masks. No Monte Carlo.
"""
import itertools,json
from pathlib import Path
import numpy as np
from outage_core import ROOT,R

def exact(regime):
 rates=np.array([2.4,1.5,.85]);gate=np.array([.04,.08,.16]);back=np.array([.003,.006,.009]);reservefail=np.array([.01,.015,.02]);mp=[.80,.18,.02];p_missing=0.;rbase=0.;rcheap=0.
 modes=[(j,j,j) for j in range(3)] if regime=='shared_shocks' else list(itertools.product(range(3),repeat=3))
 for mode in modes:
  pm=mp[mode[0]] if regime=='shared_shocks' else np.prod([mp[j] for j in mode]);mode=np.array(mode);slow=np.where(mode==1,3.5,1);slowr=np.where(mode==1,1.4,1)
  for g in itertools.product([0,1],repeat=3):
   g=np.array(g);pg=np.prod(np.where(g,gate,1-gate))
   for b in itertools.product([0,1],repeat=3):
    b=np.array(b);pb=np.prod(np.where(b,back,1-back));w=pm*pg*pb;alive=~((mode==2)|g.astype(bool)|b.astype(bool));ralive=~((mode==2)|b.astype(bool));m=np.where(alive,np.exp(-2*rates*.85/slow),1.)
    p_missing+=w*(1-np.prod(1-m));rcheap+=w*(1-np.prod(np.where(alive,1-np.exp(-2*rates*1.85/slow),0.)))
    for bits in itertools.product([0,1],repeat=3):
     mask=np.array(bits,bool);k=mask.sum()
     if not k:continue
     pr=np.prod(np.where(mask,m,1-m));bf=np.where(alive,np.exp(-2*rates*(3-.15*k)/slow),1.)
     cutoff=3/(1+.25*(k-1));rf=np.where(ralive,reservefail+(1-reservefail)*np.exp(-2*(cutoff-.10)/slowr),1.)
     rbase+=w*pr*(1-np.prod(np.where(mask,1-bf*rf,1.)))
 return dict(regime=regime,missing=float(p_missing),risk_reactive=float(rbase),risk_wait2=float(rcheap),wait_reactive=float(1+3*p_missing),wait_wait2=float(1+p_missing))

if __name__=='__main__':
 out=R/'audit_design';out.mkdir(exist_ok=True);res=[exact(r) for r in ['independent_groups','shared_shocks']];(out/'analytic_evaluation.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
