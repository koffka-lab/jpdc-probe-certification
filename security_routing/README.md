# Security-aware route qualification supplement

This separately frozen simulation applies the unchanged protected acquisition controls to unreachable continuation bundles and node-level DoS congestion. It is not a live attack, new routing protocol, production security guarantee or proof that qualification should always be initiated.

- [Protocol](PROTOCOL.md): complete threat model, parameter ranges, cost and error allocations.
- [Results](RESULTS.md): all qualification and mission contrasts, including unfavorable service outcomes.
- [Freeze commit](https://github.com/koffka-lab/jpdc-probe-certification/commit/ac29c7197587602e73d450117213c1e8795b21b5): public before confirmation.
- `FREEZE.json`: hashes of the frozen source and analysis.
- `validation.json`: reconstruction of 2400 acquisitions and 1,448,159 observations.
- The full archive includes all 48 confirmation contracts, three implementation pilots, code, logs, raw indexed counts, mission states and checksums.

## Reproduction

Python 3, NumPy, SciPy and pandas are required. Extract the complete archive and run:

```sh
python security_routing/check_model.py
python security_routing/experiment.py
python security_routing/analyze.py
python security_routing/report.py
```

`experiment.py` resumes existing records without replacing them. For a fresh replication, copy the directory and move its `records` directory aside; CPU timings will differ. Do not label a new run as the original frozen observations. Validation regenerates random counts and reconciles accounting; it does not independently reimplement every confidence-bound proof.

The 480 qualification workflows use 48 independent contracts. The 240 missions reuse the first 24 contracts and are not independent of those snapshots. All methods share source access, allocation, route selection, reset audit conditions and fallback; the intervention is stopping. The three mission investigators have identical delivery outcomes. Immediate robust operation has better delivery, so lower cost against it is a service tradeoff, not equal-service dominance. Reset-audit certificates are nominal for persistent mission queues. Sustained common-mode loss of the fallback is outside the threat model.

Earlier development history is retained in `DEVELOPMENT_HISTORY_RETAINED.md` and the existing repository archives; condensing the manuscript does not withdraw unfavorable results.

Complete records: [Security_Routing_Supplement.zip](https://github.com/koffka-lab/jpdc-probe-certification/blob/main/supplement/Security_Routing_Supplement.zip).
