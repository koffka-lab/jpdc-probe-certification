from prospective import *

def report():
 df=pd.read_csv(P/'tcp/summary.csv');lines=[];checks=0
 for m in ['reactive','adaptive','direct_seq']:
  g=df[df.method==m];lines.append(f"{ {'reactive':'Reactive','adaptive':'BPA','direct_seq':'Sequential direct'}[m]} & {int(g.admitted.sum())}/4 & {g.planning_n.mean():.0f} & {g.acquisition_wall.mean():.3f} & {g.job_seconds.mean():.3f} & {g.worker_cpu.mean():.3f} & {g.bytes.mean()/1e9:.3f}\\\\")
 for path in (P/'tcp').glob('4*.json'):
  d=json.loads(path.read_text());z=dict(np.load(path.with_suffix('.npz')));assert float(DEAD[z['action']].sum())==d['acquisition'];assert d['extra_wait']<=d['budget'];assert d['admitted'] and not d['upgraded'];assert np.allclose(d['policy'],REACT);checks+=1
 (ROOT/'manuscript/tables/prospective_physical.tex').write_text('\n'.join(lines)+'\n')
 (P/'tcp/verification.txt').write_text(json.dumps(dict(endpoints=checks,raw_rounds=int(df.raw_rounds.sum()),deployment_rounds=int(df.training_rounds.sum()),all_ledger_checks=True,all_nominal_admissions=True,all_return_reactive=True),indent=2))
 text=r'''All twelve physical workflow endpoints are nominally admitted, and every admitted output remains reactive. BPA and sequential direct each acquire 1,800 planning observations before later expansion is blocked by the resource guard. The observed-margin gate does not prevent this exploration: baseline empirical risks are between zero and .05 in these four contracts. Thus a low measured baseline risk is not sufficient evidence that candidate discovery will repay its cost.

\begin{table}[t]\centering\small
\caption{Four new single-host TCP contracts. Values are means; acquisition includes every failed planning/audit phase. Job time includes startup, acquisition, controller overhead and 120 actual training rounds. Worker CPU and bytes are acquisition totals, not additional wall-time charges.}\label{tab:prospectivephysical}
\begin{tabular}{lrrrrrr}\toprule
Workflow&Admit&Plan rows&Acquire s&Job s&Worker CPU s&GB\\\midrule
\tableinput{tables/prospective_physical.tex}
\bottomrule\end{tabular}\end{table}

Mean complete job time is 42.013 seconds for BPA, 46.483 for sequential direct and 1.623 for reactive. Mean acquisition worker CPU is 12.014, 13.012 and .167 seconds respectively; mean transferred acquisition bytes are 3.729, 4.029 and .051 GB. All this unsuccessful work is retained in the accounting. No physical deployment saving is demonstrated. BPA spends less than sequential direct in the point estimate, but four contracts and shared-host timing do not establish a population superiority claim. The observations favor choosing reactive directly in the measured configuration.

The physical outcome is not evidence of an isolated simulator-to-execution transfer failure. Runtime outcome laws, candidate quality and acquired planning prefixes also differ. Moreover, the injected persistence and evolving deployment model are not certified by the fixed audit. These results support feasibility, screening and accounting conclusions with nominal physical bounds; they do not establish reliability over the assumed 60,000-round horizon. The earlier matched persistence/interference experiments remain in the retrospective supplement and do not convert these nominal bounds into guarantees.
'''
 (ROOT/'manuscript/prospective_physical_results.tex').write_text(text)
 print('physical verification',checks,'endpoints',int(df.raw_rounds.sum()),'acquired rounds')
if __name__=='__main__':report()
