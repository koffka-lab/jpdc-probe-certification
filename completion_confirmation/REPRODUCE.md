# Reproduce the independent structural confirmation

The controllers, complete design, analysis and dependency hashes were published before outcomes in commit `5ea1baee715dc088ea6728322c59f3c5c5bb1d95`. The experiment contains 720 fresh contracts and 2880 separately executed live workflows. It is independent of the earlier 272-contract outcomes; its generating laws are a prespecified scientific design, not an independently sampled field population.

Download `Completion_Confirmation.zip` from this directory, verify its SHA256 against `Completion_Confirmation.sha256`, and extract into an empty directory. It includes the necessary existing controller and confidence code at the paths recorded by the freeze, all acquired records, scripts and results. Python 3.12 with NumPy 2.3.5, SciPy 1.17.0 and pandas 2.2.3 was used. From the extraction root run:

```bash
python3 completion_confirmation/analyze.py
python3 completion_confirmation/validate.py
python3 completion_confirmation/context_summary.py
```

The first command verifies frozen source hashes and reconstructs all summary comparisons. The second independently reconstructs acquisition costs and confidence intersections, checks final gates and verifies structural-stop predicates. The third supplies the full context-count breakdown requested by the protocol. Measured controller timings are retained, not fabricated by replay.

To generate a fresh execution with the same frozen seeds, use a separate extraction and run `python3 completion_confirmation/study.py --out completion_confirmation/rerun_records`. The script refuses to overwrite existing records. Timing will differ across hosts; analysis of the archived run is the authoritative reproduction. Never pool a rerun into confirmation or choose whichever timing is favorable.

## Prespecified findings

Both preservation criteria pass: no lost replacement in any cell; all 120 comfortable high-quota contracts replace. Every individual replacement agrees with variance across all 720 contracts, with 190 successes. The simultaneous lost-replacement probability upper bound is 0.03911 per cell; the comfortable high-quota success lower bound is 0.96089. These are unconditional probabilities within the declared cells, not equivalence conditional on successful replacement.

The near-binding, quota-24 cell saves 37.4% in wasted acquisition relative to variance, with adjusted paired cost interval [-756.7,-501.1] normalized units. The static cold-probe comparator does not reproduce this saving. This cell has no replacements under any workflow: it demonstrates avoidance of unaffordable certification attempts, not deployment of the target. The separate comfortable high-quota cell establishes that screening preserves useful replacements when they occur.

The broader constrained portfolio reduces failed-attempt expenditure by 12.7%, below the prespecified 20% meaningfulness target. That criterion fails and remains reported. Its paired cost interval is [-667.5,-493.7], and its unconditional lifecycle reduction is only 0.058%. Some comfortable settings add processing overhead. The threshold heuristic spends less in several settings and preserves the same observed replacements, so economic superiority over threshold stopping is not established. The structural rule instead supplies a certificate-specific exclusion guarantee.

All cell results, controls, failed attempts and timing charges are retained. No new physical TCP or GPU study was conducted. Evidence lifetime, wall-time savings and transfer to deployment are not established by these simulator experiments.
