from pathlib import Path
import pandas as pd
p=Path(__file__).resolve().parent;d=pd.read_csv(p/'outcomes.csv')
d['waste']=d.additional.where(~d.success,0)
s=d.groupby(['cell','C','method']).agg(n=('success','size'),replacements=('success','sum'),additional=('additional','mean'),waste=('waste','mean'),total=('total','mean'),screen_seconds=('screen_cpu','mean')).reset_index()
s.to_csv(p/'context_summary.csv',index=False);print('Wrote',len(s),'context-specific summaries')
