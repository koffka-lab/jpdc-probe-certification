"""Frozen, independent prefix evaluation. No test outcomes tune any controller."""
from pathlib import Path
import sys,time,json,gzip,pickle,hashlib
import numpy as np
from prototype import trajectory,make_env
from learn import evaluate

def contract(i):
 if i<80:
  seed=800000+i;e,L=make_env(seed,C=[8,32,128][i%3]);rng=np.random.default_rng(seed+912);C=len(e['p']);e['q']=rng.uniform(.26,.38,C).tolist();e['p']=rng.uniform(.55,.8,C).tolist();e['b']=rng.uniform(.02,.035,C).tolist();e['prior']=[3000]*C;L=480000.;panel='favorable'
 elif i<240:
  seed=810000+i;e,L=make_env(seed,C=[2,8,32,64,128,256][i%6]);panel='mixed'
 else:
  seed=820000+i;C=[512,2048][i%2];e,L=make_env(seed,C=C);rng=np.random.default_rng(seed+912);e['p']=rng.uniform(.55,.8,C).tolist();e['b']=rng.uniform(.02,.035,C).tolist();e['q']=rng.uniform(.26,.38,C).tolist();e['prior']=[3000]*C;L=15360000.;panel='scale'
 return seed,e,L,panel

def main():
 out=Path('rl_revision/confirmation');out.mkdir(exist_ok=True);model=pickle.loads(Path('rl_revision/frozen_model.pkl').read_bytes());meta=json.loads(Path('rl_revision/frozen_training.json').read_text());chosen=meta['chosen'];start=time.perf_counter()
 for i in range(272):
  seed,e,L,panel=contract(i);d=trajectory(seed,e,L);d['panel']=panel;d['evaluations']={}
  for mode in ['variance','screen','rl','rl_screen','threshold','fraction','forecast','fuzzy']:
   par=chosen.get(mode,chosen['rl'] if mode=='rl_screen' else 1);d['evaluations'][mode]=evaluate(d,model,margin=par,mode=mode,factor=par)
  (out/f'{seed}.json.gz').write_bytes(gzip.compress(json.dumps(d).encode()));print(i,panel,len(e['p']),d['success'],{k:(x['success'],round(x['excess'])) for k,x in d['evaluations'].items()},flush=True)
 (out/'RUN.json').write_text(json.dumps(dict(seconds=time.perf_counter()-start,n=272)))
if __name__=='__main__':main()
