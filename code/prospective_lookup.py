"""Standardized online action-sampling computation tariff, after timed TCP panel.
This is an accounting sensitivity, not a physical runtime bound.
"""
from prospective import *

def benchmark():
 policies={'reactive':REACT,'uniform':UNIFORM}
 paths=sorted((P/'confirmation').glob('*_adaptive.json'))
 for path in paths:
  d=json.loads(path.read_text())
  if d['upgraded']:
   pol=np.array(d['policy']);key=hashlib.sha256(pol.tobytes()).hexdigest();policies[key]=pol
  if len(policies)>=34:break
 rows=[]
 for key,pol in policies.items():
  vals=[];rng=np.random.default_rng(89501)
  for block in range(5):
   start=time.perf_counter()
   for i in range(500):draw_policy(pol,np.array([i%27]),rng)
   vals.append((time.perf_counter()-start)/500)
  rows.append(dict(policy=key,seconds_per_call=float(np.median(vals)),blocks=vals))
 fee=float(np.median([r['seconds_per_call'] for r in rows]));(P/'lookup_tariff.json').write_text(json.dumps(dict(standardized_fee_seconds=fee,policy_count=len(rows),rows=rows,scope='Median measured online sampling cost; applied equally per acquired and deployed round. Not a deterministic upper bound.'),indent=2))
 df=pd.read_csv(P/'confirmation/independent_evaluation.csv');df['acquired_rows']=0
 for i,row in df.iterrows():
  z=np.load(P/'confirmation'/f'{row.regime}_{row.seed}_{row.H}_{row.method}.npz');df.loc[i,'acquired_rows']=len(z['h'])
 df['lookup_seconds']=fee*(df.acquired_rows+df.H*df.admitted)
 for tau in [.002,.006]:
  df[f'charged_seconds_{int(1000*tau)}ms']=tau*(df.acquisition+df.H*df.wait.fillna(0))+df.cpu_seconds+df.lookup_seconds
 df.to_csv(P/'confirmation/computation_charged.csv',index=False)
 df.groupby(['regime','H','method']).agg(lookup_seconds=('lookup_seconds','mean'),controller_seconds=('cpu_seconds','mean'),total_seconds_2ms=('charged_seconds_2ms','mean'),total_seconds_6ms=('charged_seconds_6ms','mean')).to_csv(P/'confirmation/computation_summary.csv')
 print('standardized online sampling fee',fee,'seconds; policies',len(rows))

if __name__=='__main__':benchmark()
