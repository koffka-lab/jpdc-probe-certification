"""Post-experiment computation tariff and extended-precision evaluator checks."""
from audit_design import *
from audit_exact import exact
OUT=AOUT/'analysis'
def main():
 policies=[(1-a)*REACT+a*CHEAP for a in [0,.05,.1,.15,.2,.25,.5,1]];rows=[]
 for j,p in enumerate(policies):
  rng=np.random.default_rng([90301,j]);vals=[]
  for b in range(7):
   start=time.perf_counter()
   for t in range(1000):draw_policy(p,np.array([t%27]),rng)
   vals.append((time.perf_counter()-start)/1000)
  rows.append(dict(a=[0,.05,.1,.15,.2,.25,.5,1][j],block_seconds=vals,median=float(np.median(vals))))
 fee=float(np.median([x['median'] for x in rows]));(OUT/'sampling_tariff.json').write_text(json.dumps(dict(seconds_per_action=fee,policies=rows,scope='Standardized measured sensitivity, not deterministic bound'),indent=2))
 all=[]
 for filename in ['endpoints.csv','target_endpoints.csv']:
  d=pd.read_csv(OUT/filename);counts=[]
  for _,r in d.iterrows():
   name=f'{r.case}_{r.seed}_{r.target}_{r.method}.npz' if 'target' in d else f'{r.case}_{r.seed}_{r.L}_{r.method}.npz';counts.append(len(np.load(AOUT/r.split/name)['h']))
  d['acquired_rows']=counts;d['sampling_seconds']=fee*(d.acquired_rows+d.L*d.admitted)
  for tau in [.002,.006]:d[f'charged_{int(1000*tau)}ms']=tau*d.total_exact+d.cpu_seconds+d.sampling_seconds
  d.to_csv(OUT/filename.replace('.csv','_computation.csv'),index=False);all.append(d)
 d=pd.concat(all,ignore_index=True);d.groupby(['split','case','L','method'],dropna=False).agg(controller_seconds=('cpu_seconds','mean'),sampling_seconds=('sampling_seconds','mean'),charged_seconds_2ms=('charged_2ms','mean'),charged_seconds_6ms=('charged_6ms','mean')).to_csv(OUT/'computation_summary.csv')
 # Same finite sum evaluated in extended precision; MC is the independent check.
 import audit_exact
 src=Path(audit_exact.__file__).read_text()
 for txt in ['[2.4,1.5,.85]','[.04,.08,.16]','[.003,.006,.009]','[.01,.015,.02]']:src=src.replace('np.array('+txt+')','np.array('+txt+',dtype=np.longdouble)')
 src=src.replace('mp=[.80,.18,.02]','mp=np.array([.80,.18,.02],dtype=np.longdouble)');ns={'__name__':'precision_check'};exec(compile(src,'extended_evaluator','exec'),ns);res=[]
 for reg in ['independent_groups','shared_shocks']:
  x=exact(reg);y=ns['exact'](reg);delta={k:abs(x[k]-y[k]) for k in x if k!='regime'};assert max(delta.values())<1e-12;res.append(dict(regime=reg,absolute_differences=delta))
 (OUT/'extended_precision.json').write_text(json.dumps(res,indent=2));print('sampling fee',fee);print(json.dumps(res,indent=2))
if __name__=='__main__':main()
