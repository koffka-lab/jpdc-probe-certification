"""Replay saved evidence and generate every reported table and figure."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from concurrent.futures import ProcessPoolExecutor
import json,ast
import numpy as np,pandas as pd
from scipy.stats import t as student
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from outage_core import *
from outage_learning import data,Learner,NAMES,IMAGES,OUT
T=ROOT/'manuscript/tables';T.mkdir(exist_ok=True);F=ROOT/'figures';F.mkdir(exist_ok=True)
ALL=METHODS[:-1]+['envelope','oracle'];LABEL['envelope']='Envelope audit';DLABEL=dict(zip(NAMES,['CIFAR-10','Fashion','FEMNIST','HAR','Spam','Shuttle','Drive']))

def ci(x):
 x=np.asarray(x,float);m=x.mean();h=student.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x)) if len(x)>1 else 0.;return m,m-h,m+h

def nondominated(x):return ~np.any(np.all(x[:,None,:]<=x[None,:,:]+1e-10,axis=2)&np.any(x[:,None,:]<x[None,:,:]-1e-10,axis=2),axis=0)

def replay(row):
 d,parts=data(row['dataset'],int(row['seed']));net=Learner(d,int(row['seed']),row['dataset'] in IMAGES);z=np.load(OUT/'models'/f"{row['key']}.npz");net.v=z['params'];m,p,r=net.evaluate(d['Xt'],d['yt']);assert np.array_equal(p,z['predictions']);assert np.allclose(r,z['class_recalls'],equal_nan=True)
 for k in ['accuracy','balanced_accuracy','loss']:assert np.isclose(m[k],row[k],atol=1e-6),(row['key'],k)
 if row['dataset']=='femnist':
  u,up,_=net.evaluate(d['Xu'],d['yu']);assert np.array_equal(up,z['unseen_predictions']);assert np.isclose(u['balanced_accuracy'],row['unseen_balanced_accuracy'])
 df=pd.read_csv(OUT/'rounds'/f"{row['key']}.csv");assert len(df)==row['rounds'];assert np.array_equal(df.failure,(df[['g0','g1','g2']].to_numpy()==0).any(1));assert df.invited.sum()==z['invited'].sum();assert df.received.sum()==z['received'].sum();assert np.all(z['invited']>=row['base_invitations_per_client']);assert np.isclose(df.deadline.sum(),row['simulated_time']);assert np.isclose(df.failure.mean(),row['failure']);assert np.array_equal(df.bytes_down,df.invited*(4*row['parameters']+16));assert np.array_equal(df.bytes_accepted,df.received*(4*row['parameters']+16));assert np.array_equal(df.bytes_late,df.late_uploads*(4*row['parameters']+16));assert df.bytes_down.sum()+df.bytes_accepted.sum()+df.bytes_late.sum()==row['bytes'];assert np.array_equal(df.wasted_gradients,df.invited-df.received)
 # Regenerate the known, action-specific network stream independently of saved traces.
 w=worlds(int(row['rounds']),np.random.SeedSequence([int(row['seed']),REGIMES.index(row['regime']),501]),row['regime']);o=outcome(w,df.action.to_numpy());assert np.array_equal(o['counts'],df[['g0','g1','g2']].to_numpy());assert np.array_equal(w['h'],df.history)
 return True

def main():
 d=pd.concat([pd.read_csv(OUT/'main.csv'),pd.read_csv(OUT/'envelope.csv')],ignore_index=True);assert len(d)==910 and d.key.is_unique;assert (d.groupby(['dataset','method','regime']).size()==5).all();assert np.isfinite(d.loss).all();assert len(pd.read_csv(OUT/'development.csv'))==35
 with ProcessPoolExecutor(max_workers=5) as ex:
  for i,result in enumerate(ex.map(replay,d.to_dict('records'))):
   if (i+1)%100==0:print('replayed',i+1,'/910',flush=True)
 d.to_csv(R/'main.csv',index=False)
 for regime in REGIMES:
  lines=[]
  for method in ALL:
   cells=[]
   for name in NAMES:
    g=d[(d.dataset==name)&(d.method==method)&(d.regime==regime)];m,l,u=ci(g.balanced_accuracy);cells.append(f'{100*m:.1f} $\\pm$ {50*(u-l):.1f}')
   lines.append(LABEL[method]+' & '+' & '.join(cells)+r' \\')
  (T/f'accuracy_{regime}.tex').write_text('\n'.join(lines)+'\n')
 pairs=[];fronts=[];endpoints=[]
 for (name,regime),g in d.groupby(['dataset','regime']):
  z=g.pivot(index='seed',columns='method',values='balanced_accuracy');zm=g.pivot(index='seed',columns='method',values='matched_accuracy');zt=g.pivot(index='seed',columns='method',values='simulated_time')
  for comparator in ['reactive','long','certified','empirical']:
   m,l,u=ci(z.envelope-z[comparator]);mm,ll,uu=ci(zm.envelope-zm[comparator]);pairs.append(dict(dataset=name,regime=regime,comparator=comparator,difference=m,lower=l,upper=u,matched_difference=mm,matched_lower=ll,matched_upper=uu,time_ratio=float((zt.envelope/zt[comparator]).mean())))
  cfg=[x for x in ALL if x!='oracle'];means=g.groupby('method')[['balanced_accuracy','simulated_time','bytes','failure']].mean().loc[cfg];a=means.to_numpy();a[:,0]=1-a[:,0];f3=nondominated(a[:,:3]);f4=nondominated(a)
  for j,m in enumerate(cfg):fronts.append(dict(dataset=name,regime=regime,method=m,three_objective_front=bool(f3[j]),four_objective_front=bool(f4[j])))
  for method,x in g.groupby('method'):
   reached=x[x.target_reached];endpoints.append(dict(dataset=name,regime=regime,method=method,target=float(x.target.iloc[0]),reached=int(x.target_reached.sum()),runs=5,median_observed_time_if_reached=float(reached.time_to_target.median()) if len(reached) else None,matched_accuracy=x.matched_accuracy.mean(),matched_observation_time=x.matched_observation_time.mean(),time_budget=x.matched_time_budget.iloc[0]))
 pa=pd.DataFrame(pairs);pa.to_csv(R/'paired_comparisons.csv',index=False);pd.DataFrame(fronts).to_csv(R/'pareto.csv',index=False);pd.DataFrame(endpoints).to_csv(R/'time_targets.csv',index=False)
 lines=[]
 for name in NAMES:
  p=pa[(pa.dataset==name)&(pa.regime=='shared_shocks')&(pa.comparator=='reactive')].iloc[0];lines.append(f"{DLABEL[name]} & {100*p.difference:.2f} & [{100*p.lower:.2f}, {100*p.upper:.2f}] & {100*p.matched_difference:.2f} & [{100*p.matched_lower:.2f}, {100*p.matched_upper:.2f}] & {p.time_ratio:.2f} "+r'\\')
 (T/'paired.tex').write_text('\n'.join(lines)+'\n')
 net=pd.read_csv(R/'network.csv');ns=net[net['mode']=='iid'].groupby(['regime','method'])[['failure','time','reserves','missing_mass']].mean();lines=[]
 for method in ALL:
  cells=[]
  for regime in REGIMES:
   r=ns.loc[(regime,method)];cells.extend([f'{100*r.failure:.2f}',f'{r.time:.3f}',f'{r.reserves:.2f}'])
  lines.append(LABEL[method]+' & '+' & '.join(cells)+r' \\')
 (T/'network.tex').write_text('\n'.join(lines)+'\n')
 cal=pd.read_csv(R/'calibration.csv');assert len(cal)==3200
 for row in cal.itertuples():
  n=json.loads(row.matched_n);k=json.loads(row.matched_k);b=json.loads(row.bounds);assert np.allclose(b,[upper(kk,nn,DELTA/9) for kk,nn in zip(k,n)])
  truth=np.load(R/f'calibration_fixture_{row.regime}.npz')['truth'];assert row.simultaneous_coverage==bool(np.all(np.array(b)>=truth-1e-12))
 cs=cal.groupby(['logger','budget'])[['simultaneous_coverage','certified','mean_accepted','audit_time','audit_reserves']].mean().reset_index();cs.to_csv(R/'calibration_summary.csv',index=False);lines=[]
 for r in cs.itertuples():lines.append(f"{r.logger.replace('_',' ')} & {r.budget:,} & {100*r.simultaneous_coverage:.1f} & {100*r.certified:.1f} & {r.mean_accepted:.1f} "+r'\\')
 (T/'calibration.tex').write_text('\n'.join(lines)+'\n')
 controlled=pd.read_csv(R/'controlled.csv');assert len(controlled)==12000;assert np.all(controlled.mean_gradient_squared<=controlled.empirical_path_enclosure+1e-12);ct=controlled.groupby('method')[['mean_gradient_squared','failure','certificate_bound']].mean();lines=[]
 for method in ['short','long','reactive','certified','envelope','oracle']:
  r=ct.loc[method];lines.append(f'{LABEL[method]} & {r.mean_gradient_squared:.6f} & {r.failure:.4f} & {r.certificate_bound:.4f} '+r'\\')
 (T/'controlled.tex').write_text('\n'.join(lines)+'\n')
 # Audit overhead includes planning and calibration waiting, and a conservative downlink-only payload lower bound.
 audit=[]
 for regime in REGIMES:
  for seed in range(5):
   c=build_contract(seed,regime);en=build_envelope(seed,regime)
   for method in ['certified','envelope']:
    tm=c['planning_audit_time']+(c['calibration_audit_time'] if method=='certified' else en['audit_time']);invitations=c['audit_invitations'] if method=='certified' else int(6*c['nplan']+np.load(R/'contracts'/f'{regime}_{seed}_9000_9000_plan.npz')['reserves'].sum()+en['audit_invitations'])
    ng=net[(net.regime==regime)&(net.seed==seed)&(net['mode']=='iid')].set_index('method');saving=float(ng.loc['reactive','time']-ng.loc[method,'time']);break_even=tm/saving if saving>0 else np.inf
    audit.append(dict(regime=regime,seed=seed,method=method,audit_waiting=tm,audit_invitations=invitations,training_wait_saving=saving,rounds_to_amortize_wait=break_even))
 ad=pd.DataFrame(audit);ad.to_csv(R/'audit_amortization.csv',index=False)
 # Natural writer and class-tail endpoints remain visible regardless of comparative direction.
 fw=d[(d.dataset=='femnist')&(d.regime=='shared_shocks')].groupby('method')[['balanced_accuracy','writer_macro','writer_p10','unseen_balanced_accuracy','tail_recall']].mean();lines=[]
 for method in ALL:
  r=fw.loc[method];lines.append(LABEL[method]+' & '+' & '.join(f'{100*v:.1f}' for v in r)+r' \\')
 (T/'writers.tex').write_text('\n'.join(lines)+'\n');fw.to_csv(R/'writer_summary.csv')
 pv={x['dataset']:x for x in json.loads((ROOT/'data/expanded/provenance.json').read_text())['datasets']};pv.update({x['dataset']:x for x in json.loads((ROOT/'data/vision/provenance.json').read_text())});lines=[]
 for name in NAMES:
  x=pv[name];shape=str(x['features']) if 'features' in x else '$'+r'\times'.join(map(str,x['shape']))+'$';lines.append(f"{DLABEL[name]} & {x['train']:,} & {x['validation']:,} & {x['test']:,} & {shape} & {x['classes']} & {240 if name=='femnist' else 24} & {600 if name in IMAGES else 120} "+r'\\')
 (T/'datasets.tex').write_text('\n'.join(lines)+'\n')
 tcp=pd.read_csv(R/'tcp/summary.csv');assert len(tcp)==15
 for r in tcp.itertuples():
  dat,_=data('har',r.seed);n=Learner(dat,r.seed,False);z=np.load(R/'tcp'/f'model_{r.seed}_{r.method}.npz');n.v=z['params'];mm,pp,_=n.evaluate(dat['Xt'],dat['yt']);assert np.array_equal(pp,z['predictions']);assert np.isclose(mm['balanced_accuracy'],r.balanced_accuracy)
  tr=pd.read_csv(R/'tcp'/f'rounds_{r.seed}_{r.method}.csv');ctt=np.array([json.loads(x) for x in tr.counts]);assert np.array_equal((ctt==0).any(1),tr.failure);inv=np.bincount(np.concatenate([np.array(ast.literal_eval(x)) for x in tr.initial_ids]),minlength=24);assert np.all(inv==30)
 ts=tcp.groupby('method')[['accuracy','balanced_accuracy','failure','wall','drain','bytes','late']].mean();lines=[]
 for method in ['long','reactive','envelope']:
  x=ts.loc[method];lines.append(f'{LABEL[method]} & {100*x.balanced_accuracy:.1f} & {100*x.failure:.1f} & {x.wall:.3f} & {x.drain:.3f} & {x.bytes/1e6:.2f} '+r'\\')
 (T/'tcp.tex').write_text('\n'.join(lines)+'\n')
 plt.rcParams.update({'font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
 fig,ax=plt.subplots(figsize=(8,4.5));mat=np.array([[d[(d.dataset==n)&(d.method==m)&(d.regime=='shared_shocks')].balanced_accuracy.mean() for n in NAMES] for m in ALL]);im=ax.imshow(mat*100,aspect='auto',vmin=0,vmax=100,cmap='viridis');ax.set_xticks(range(7),[DLABEL[n] for n in NAMES]);ax.set_yticks(range(len(ALL)),[LABEL[m] for m in ALL])
 for i in range(len(ALL)):
  for j in range(7):ax.text(j,i,f'{100*mat[i,j]:.1f}',ha='center',va='center',fontsize=7,color='white' if mat[i,j]<.55 else 'black')
 fig.colorbar(im,ax=ax,label='Balanced accuracy (%)');fig.tight_layout();fig.savefig(F/'accuracy.pdf');plt.close(fig)
 fig,axs=plt.subplots(1,2,figsize=(8,3.1))
 for logger,color in [('uniform','#666666'),('envelope','#0072B2'),('blocked_naive','#D55E00'),('blocked_thinned','#009E73')]:
  x=cs[cs.logger==logger];axs[0].plot(x.budget,x.simultaneous_coverage,'o-',label=logger.replace('_',' '),color=color);axs[1].plot(x.budget,x.certified,'o-',color=color)
 axs[0].axhline(.95,color='black',ls='--',lw=.7);axs[0].set_ylabel('Simultaneous coverage');axs[1].set_ylabel('Policy admitted fraction')
 for ax in axs:ax.set_xscale('log');ax.set_xlabel('Logged audit rounds');ax.set_ylim(0,1.03)
 axs[0].legend(fontsize=6);fig.tight_layout();fig.savefig(F/'calibration.pdf');plt.close(fig)
 fig,axs=plt.subplots(2,4,figsize=(9,4.5));colors={'reactive':'#777777','certified':'#D55E00','envelope':'#0072B2','oracle':'#009E73'}
 for ax,name in zip(axs.ravel(),NAMES):
  for method,color in colors.items():
   g=d[(d.dataset==name)&(d.method==method)&(d.regime=='shared_shocks')];curves=[pd.read_csv(OUT/'checkpoints'/f'{k}.csv') for k in g.key];x=np.mean([c.simulated_time for c in curves],axis=0);y=np.mean([c.balanced_accuracy for c in curves],axis=0);ax.plot(x,y*100,label=LABEL[method],color=color)
  ax.set_title(DLABEL[name]);ax.set_xlabel('Simulated time units');ax.set_ylabel('Balanced accuracy (%)')
 axs.ravel()[-1].axis('off');axs.ravel()[-1].legend(*axs.ravel()[0].get_legend_handles_labels(),loc='center',fontsize=7);fig.tight_layout();fig.savefig(F/'learning_time.pdf');plt.close(fig)
 report=dict(status='PASS',main_runs=910,main_rounds=int(d['rounds'].sum()),development_runs=35,saved_neural_models_replayed=925,calibration_batches=3200,controlled_paths=12000,controlled_steps=12000000,physical_training_runs=15,physical_training_rounds=1800,physical_audit_rounds=13500,primary_datasets=NAMES,methods=13,paired_seeds=5,table_count=len(list(T.glob('*.tex'))))
 (R/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)

if __name__=='__main__':main()
