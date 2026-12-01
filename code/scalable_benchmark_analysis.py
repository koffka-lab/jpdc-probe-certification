"""Reproduce the block-bootstrap summary of the requested timing extension."""
from scalable_acquisition import OUT
import pandas as pd,numpy as np,json
df=pd.read_csv(OUT/'analysis/search_benchmark_2048.csv');assert len(df)==120
x=df.pivot(index='block',columns=['kind','direct'],values='seconds').to_numpy();rng=np.random.default_rng(45001);boot=np.median(x[rng.integers(0,30,(10000,30))],axis=(1,2))
report=dict(contexts=2048,states=30,timings=120,median_seconds=float(np.median(x)),block_bootstrap95=np.quantile(boot,[.025,.975]).tolist(),maximum_iterations=int(df.iterations.max()),maximum_gap=float(df.gap.max()),score_array_bytes=int(df.score_array_bytes.max()),freeze_commit='d3ca1022089f97a7a3a22134b85c6b143e293aee',scope='Post-confirmation user-requested extension; source-search timing only')
(OUT/'analysis/search_2048_summary.json').write_text(json.dumps(report,indent=2));print(report)
