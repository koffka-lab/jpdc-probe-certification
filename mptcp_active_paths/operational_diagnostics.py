"""Descriptive stopping decomposition and exploratory renewal-frequency boundary."""
from pathlib import Path
import json,gzip
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;D=pd.read_csv(P/'outcomes.csv')
reasons=D.groupby(['quota','method','reason']).agg(workflows=('block','count'),replacements=('replacement','sum'),mean_acquisition_seconds=('acquisition_wall','mean'),mean_secondary_bytes=('secondary_acquisition_bytes','mean')).reset_index()
reasons.to_csv(P/'stopping_reasons.csv',index=False)
# Baseline secondary traffic is reconstructed rather than inferred from all-path bytes.
history=[]
for f in sorted((P/'records').glob('[0-9][0-9][0-9].json.gz')):
 b=json.loads(gzip.decompress(f.read_bytes()));ep=b['epochs'][0];base=ep.get('baseline')
 if base:
  lo=base['begin']['before'];hi=base['end']['counters']
  sec=sum(v['tx_bytes']+v['rx_bytes']-lo[k]['tx_bytes']-lo[k]['rx_bytes'] for k,v in hi.items() if k!='p1')
 else:sec=np.nan
 history.append(dict(block=b['block'],secondary_history_bytes=sec))
H=pd.DataFrame(history).set_index('block').sort_index()
J=D[(D.quota==96)&(D.method=='joint')].set_index('block').sort_index();rng=np.random.default_rng(12122026);rows=[]
for control in ['guard256','priced_marginal_pure']:
 C=D[(D.quota==96)&(D.method==control)].set_index('block').sort_index();assert list(C.index)==list(J.index)==list(H.index)
 for metric,hm,goal in [('acquisition_wall',J.historical_wall.to_numpy(),.10),('secondary_acquisition_bytes',H.secondary_history_bytes.to_numpy(),.15),('complete_job_wall',J.historical_wall.to_numpy(),.05)]:
  c=C[metric].to_numpy();j=J[metric].to_numpy();diff=c-j
  def bound(d,c,h):return (d/goal-c)/h
  raw=float(bound(diff.mean(),c.mean(),hm.mean()));ix=rng.integers(0,len(c),(10000,len(c)))
  vals=bound(diff[ix].mean(1),c[ix].mean(1),hm[ix].mean(1));lo,hi=np.quantile(vals,[.025,.975])
  rows.append(dict(control=control,metric=metric,observed_saving_at_no_renewal=float(diff.mean()/c.mean()),observed_saving_at_full_renewal=float(diff.mean()/(c.mean()+hm.mean())),reference_reduction=goal,unclipped_renewal_fraction_boundary=raw,bootstrap_low=float(lo),bootstrap_high=float(hi)))
pd.DataFrame(rows).to_csv(P/'renewal_diagnostics.csv',index=False)
(P/'OPERATIONAL_DIAGNOSTICS.md').write_text('''# Additional operational diagnostics

`stopping_reasons.csv` decomposes every workflow by its recorded terminal reason.
No reason is relabelled as another stopping mechanism and failed acquisition
remains charged. The two budget strata are not pooled to hide successful-case
overhead.

`renewal_diagnostics.csv` is an exploratory accounting calculation, not another
frozen success test or an observed field renewal rate. For control expenditure
C, joint expenditure J, common renewal expense H and renewal fraction f, the
ratio of average saved expenditure to average control expenditure is
`(mean(C)-mean(J))/(mean(C)+f*mean(H))`. The reported boundary solves this
expression for the stated reference percentage. Paired blocks are bootstrapped
10,000 times; intervals are descriptive and not multiplicity adjusted.

Boundaries remain unclipped: negative values mean the reference percentage is
not attained even without renewal, and values above one mean it persists over
the entire 0–1 range of this accounting interpolation. This is not a guarantee
for any contract, an estimate of a real evidence-expiry process or a prediction
under changing outcome laws. Each renewal uses the measured historical prefix;
unannounced drift is not detected. The calculation assumes the same renewal
expense is required by every compared method. Secondary traffic sums paths 2–4.
''')
print(reasons.to_string(index=False))
