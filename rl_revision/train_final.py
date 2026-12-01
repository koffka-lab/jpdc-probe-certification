from pathlib import Path
import pickle,time,json,numpy as np
from learn import load,fit,evaluate
started=time.perf_counter();train=load('rl_revision/training_corrected',5000,5288);valid=load('rl_revision/training_corrected',5288,5384)
assert len(train)==288 and len(valid)==96
model,meta=fit(train);scores=[];required=.95*sum(d['success'] for d in valid)
for mode,vals in [('rl',[-.05,-.02,-.01,0,.01,.02]),('threshold',[.12,.13,.14,.15,.16,.18]),('fraction',[.1,.25,.5,.75,1]),('forecast',[.1,.25,.5,1,2,4,10]),('fuzzy',[.1,.25,.5,.75,.9])]:
 for value in vals:
  z=[evaluate(d,model,margin=value,mode=mode,factor=value) for d in valid]
  scores.append(dict(mode=mode,value=value,mean=float(np.mean([a['net_per_round'] for a in z])),success=sum(a['success'] for a in z)))
chosen={}
for mode in ['rl','threshold','fraction','forecast','fuzzy']:
 options=[x for x in scores if x['mode']==mode and x['success']>=required]
 if not options:options=[x for x in scores if x['mode']==mode]
 chosen[mode]=min(options,key=lambda x:x['mean'])['value']
meta.update(fit_and_tuning_seconds=time.perf_counter()-started,validation=len(valid),required_successes=required,scores=scores,chosen=chosen)
meta['generation_seconds']=json.loads(Path('rl_revision/training_corrected/GENERATION_5000.json').read_text())['seconds'];meta['offline_seconds']=meta['generation_seconds']+meta['fit_and_tuning_seconds']
Path('rl_revision/frozen_model.pkl').write_bytes(pickle.dumps(model));Path('rl_revision/frozen_training.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta,indent=2),flush=True)
