"""Matched fixed/evolving model and 1/5-round persistent outage diagnostic."""
from acquisition_tcp import System,stats,Learner,worlds,fixed_policies,np,pd,Path,R,time,json
OUT=R/'acquisition'/'model_transfer';OUT.mkdir(exist_ok=True)
def run():
    order=[(s,b,e) for s in range(5) for b in [1,5] for e in [False,True]]
    for ix in np.random.default_rng(64000).permutation(len(order)):
        seed,block,evolve=order[ix];key=f's{seed}_b{block}_e{int(evolve)}';path=OUT/(key+'.json')
        if path.exists():continue
        sy=System(seed,.002,32768);net=Learner(sy.d,seed,False);w=worlds(1000,np.random.SeedSequence([64001,seed,block]),'shared_shocks',sticky=block);rng=np.random.default_rng([64002,seed,block]);rows=[]
        try:
            for t in range(1000):
                row,G=sy.one(net,w,t,fixed_policies()['reactive'],rng,3000)
                if evolve:net.v-=1.6*G
                row['round']=t;rows.append(row)
            frame=pd.DataFrame(rows);frame.to_csv(OUT/(key+'.csv'),index=False);path.write_text(json.dumps(dict(seed=seed,block=block,evolve=evolve,failure=frame.failure.mean(),history=np.bincount(frame.history,minlength=27).tolist(),**stats(rows)),indent=2));print('model transfer',key,frame.failure.mean(),flush=True)
        finally:sy.close()
    summarize()
def summarize():
    rows=[]
    for f in OUT.glob('*.json'):
        d=json.loads(f.read_text());d.pop('history');rows.append(d)
    pd.DataFrame(rows).to_csv(OUT/'summary.csv',index=False)
if __name__=='__main__':
    import sys
    summarize() if '--analysis' in sys.argv else run()
