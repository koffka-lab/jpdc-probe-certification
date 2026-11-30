"""Independent ledger/replay checks and a least-favourable-null stopping stress test."""
from prospective import *
from scipy.stats import beta

def replay(split):
 errors=[];checked=0;stops=0;upgrades=0
 for path in (P/split).glob('*.json'):
  d=json.loads(path.read_text());z=dict(np.load(path.with_suffix('.npz')));paid=float(DEAD[z['action'][z['kind']!=0]].sum());assert paid==d['extra_wait'] and paid<=d['budget']+1e-8
  assert float(DEAD[z['action']].sum())==d['acquisition'];assert int((z['kind']==1).sum())==d['planning_n'];assert bool(log_e(d['baseline_n'],d['baseline_k'])>=np.log(50))==d['admitted']
  for design in d['designs']:
   e=design['phase'];pols=np.array(design['policies']);assert np.allclose(pols.sum(2),1) and np.min(pols)>=0
   ix=np.flatnonzero((z['kind']==2)&(z['phase']==e));tr=[t for t in d['trace'] if t['phase']==e];n=np.zeros(len(pols),int);k=n.copy();hist=np.zeros(27,int);ever=np.zeros(len(pols),bool)
   for b,t in enumerate(tr):
    ids=ix[b*BATCH:(b+1)*BATCH];assert len(ids)==BATCH;hist+=np.bincount(z['h'][ids],minlength=27)
    for j,accepted in enumerate(t['accepted']):
     n[j]+=len(accepted);k[j]+=int(z['failure'][ids[np.array(accepted,dtype=int)]].sum());ever[j]|=log_e(n[j],k[j])>=np.log(1/design['risk_alpha'])
    assert n.tolist()==t['n'] and k.tolist()==t['k'] and ever.tolist()==t['passed']
    gain=np.einsum('ha,a->h',REACT,DEAD)[None]-np.einsum('kha,a->kh',pols,DEAD);lo=gain@hist/hist.sum()-np.ptp(gain,axis=1)*np.sqrt(np.log(1/design['gain_alpha'])/(2*hist.sum()));assert np.allclose(lo,t['gain_lower']);stops+=1
  if d['chosen']:
   ch=d['chosen'];t=[t for t in d['trace'] if t['phase']==ch['phase']][-1];assert t['passed'][ch['index']] and d['H']*ch['lower_gain']>=ch['charged'];upgrades+=1
  checked+=1
 df=pd.read_csv(P/split/'summary.csv');coupled=df.groupby(['regime','seed'])[['admitted','baseline_n','baseline_k','baseline_wait']].nunique();assert (coupled<=1).all().all()
 result=dict(split=split,contracts=checked,checkpoints=stops,upgrades=upgrades,resource_guard=True,exact_ledger=True,baseline_coupling=True,risks_replayed=True,gain_bounds_replayed=True)
 (P/split/'validation_report.txt').write_text(json.dumps(result,indent=2));return result

def stress():
 # Independent vectorized experiment: predictable retention switches from .2 to 1
 # after poor evidence. Risk remains exactly epsilon; all intermediate times count.
 rng=np.random.default_rng(89201);M=10000;T=3000;N=np.zeros(M,int);K=N.copy();hit=np.zeros(M,bool)
 for t in range(T):
  nu=np.where((K+1)/(N+2)>.15,1.,.2);keep=rng.random(M)<nu;y=rng.random(M)<.15;N+=keep;K+=keep&y
  le=logsumexp(K[:,None]*np.log(THETA/.15)+(N-K)[:,None]*np.log((1-THETA)/.85),axis=1)-np.log(len(THETA));hit|=le>=np.log(50)
 k=int(hit.sum());result=dict(null_risk=.15,alpha=.02,streams=M,max_raw_observations=T,false_certificates=k,rate=k/M,upper95=float(beta.ppf(.95,k+1,M-k)))
 assert result['upper95']<.025
 # Exact conditional one-step drift for the entire composite null.
 vals=[]
 for r in [.15,.16,.3,1.]:
  f=r*(THETA/.15)+(1-r)*(1-THETA)/.85;assert np.max(f)<=1+1e-12;vals.append(float(f.max()))
 # Arbitrary direct and family loggers give exact target joint mass after thinning.
 rng=np.random.default_rng(89202);pols=rng.dirichlet(np.ones(17),size=(3,27));rho,_=cheap_logger(pols,cost=DEAD)
 for src in list(pols)+[rho]:
  rates=retention(pols,src)
  for pol,nu in zip(pols,rates):
   joint=src*np.divide(nu*pol,src,out=np.zeros_like(src),where=src>0);assert np.allclose(joint,nu*pol);assert np.allclose(joint.sum(1),nu)
 result.update(null_drift_maxima=vals,conditional_replay_identity=True)
 (P/'null_stress.json').write_text(json.dumps(result,indent=2));return result

if __name__=='__main__':
 print(stress() if '--stress' in sys.argv else replay(sys.argv[1] if len(sys.argv)>1 else 'confirmation'))
