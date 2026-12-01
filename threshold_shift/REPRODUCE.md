# Reproduce the frozen threshold-shift confirmation

Download `Threshold_Shift_Confirmation.zip`, verify `Threshold_Shift_Confirmation.sha256`, and extract into an empty directory. The archive contains the frozen controller, analysis, dependency code, all 960 records, validation and complete results. The code was frozen before outcomes at commit 0bff3d2afbcec149cb0220d808376d76b31ffc43. Python 3.12, NumPy 2.3.5, SciPy 1.17.0 and pandas 2.2.3 were used.

From the extraction root run:

```bash
python3 threshold_shift/analyze.py
python3 threshold_shift/validate.py
```

Analysis checks all frozen hashes, shared prefixes, cost caps and passing gates, then regenerates every cell contrast and factor breakdown. Validation reconstructs the numerical ledger, confidence intersections, final gates and threshold eligibility from acquired counts. Recorded computation timings remain unchanged during replay.

For a separate full rerun, use `python3 threshold_shift/study.py --out threshold_shift/rerun_records` from an otherwise untouched extraction. The script refuses to overwrite existing records. Timings vary between hosts; a rerun is not an extra confirmation population and must never be chosen instead of an unfavorable archived run. The authoritative analysis reads `threshold_shift/records`; changing that input is a new analysis and should be labeled as such.

`PROTOCOL.md` describes all criteria and guards. `RESULTS.md` reports favorable and unfavorable comparisons. `outcomes.csv` retains all 4800 workflows. `by_C.csv`, `by_tariff.csv` and `by_prior.csv` give the full prespecified factor breakdown. `FILE_SHA256SUMS.txt` authenticates the archive contents. No physical TCP or GPU study is included.
