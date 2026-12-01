# Record-size diagnostic correction

The frozen `analyze.py` has a diagnostic size-label error inherited from the
paced-record study: it enumerates chunks 1, 4 and 16 instead of this experiment's
4, 32 and 256. The original source and `deployment_sizes.csv` / `size_summary.csv`
are retained for transparent reconstruction, but those two incomplete size
tables must not be used to interpret this study.

`service_analysis.py` reconstructs every deployment record from the raw logs
and produces `deployment_sizes_corrected.csv` and `size_summary_corrected.csv`.
Counts and failures reconcile exactly to the frozen context-level outputs.
This correction was specified during the ongoing confirmation, before its
complete results. It changes no acquisition decision, raw outcome, interval,
prospective endpoint, success criterion or stopping condition.
