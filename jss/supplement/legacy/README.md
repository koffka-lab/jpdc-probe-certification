# Independent checks of three earlier studies

These are CPU calculations over saved ledgers from the [original computational supplement](https://github.com/koffka-lab/jpdc-probe-certification). They validate the reported arithmetic and paired comparisons. The measurements predate the new software cases. This check does not execute any programs from the archives, generate model responses, launch a network emulator, rerun the original controllers or independently verify the experimental design.

## Exact inputs

Download these three files into a single directory, keeping their names. Only the specified tabular members are read. The script checks every ZIP file against its complete SHA-256 digest before reading any member. A mismatch stops the check.

| Archive link | SHA-256 |
|---|---|
| [Analysis_Tables.zip](https://github.com/koffka-lab/jpdc-probe-certification/raw/refs/heads/main/optimized_completion/Analysis_Tables.zip) | `01d268bf8a56de7c8bc2a8788b04dd6ea634f83cee75122d741715aace27b1dd` |
| [MPTCP_Active_Path_Records.zip](https://github.com/koffka-lab/jpdc-probe-certification/raw/refs/heads/main/supplement/MPTCP_Active_Path_Records.zip) | `9a2222482aaa3697ac57bce68406cb153820d0b36a6607d3075c1546b6797c10` |
| [GPU_Qualification_Record.zip](https://github.com/koffka-lab/jpdc-probe-certification/raw/refs/heads/main/gpu_qualification/GPU_Qualification_Record.zip) | `f42d4667aa8cbeee1fc213a8653608409dc681cbb8c4076a993a573b70182ca7` |

The corresponding Git blob identifiers are `d6d065a9264585c7bea962764b903e770a22a0b0`, `f052b753c2dc36be307ead7a61225ddf79ad3328` and `63a08cacf74c23f6bb1ff47dbe4f5672d6b40694` in table order.

The simulation inputs are `pure_analysis_1024/outcomes.csv` and `pure_analysis_1024/contrasts.csv`. The transport inputs are `mptcp_active_paths/outcomes.csv` and `mptcp_active_paths/contrasts.csv`. The code-generation inputs are `GPU_Qualification_Record/acquisition_confirmation/results/workflows.jsonl` and `GPU_Qualification_Record/verified_comparisons.json`.

## Reproduce

Install SciPy if necessary. The check ran on CPython 3.12.16 and SciPy 1.17.0. From this folder, supply the path to the directory containing the three ZIP files.

```sh
python3 recheck.py /path/to/archives
python3 recheck.py /path/to/archives --output reproduced.csv
```

Both commands compare the independently calculated values to the original archive tables and to the 62 rows in `summary.csv`. The second command also saves a fresh summary, refusing to overwrite an existing file. The check uses relative tolerance 1e-8 and absolute tolerance 1e-7 for floating-point comparisons.

## What is checked

For each contrast, the two methods are paired by contract or block. The saving percentage is 100 times one minus the joint mean divided by the control mean. The difference and confidence limits use the original measurement units and the sign joint minus control. Intervals use the sample standard deviation of within-pair differences and a two-sided Student critical value at 1 minus 0.025 divided by the indicated multiplicity. The numerical check reproduces the original multiplicity choices. Statistical validity still depends on the corresponding sampling assumptions.

- **Simulation.** The check covers all 3,200 records in the 1,024-context pure-rule experiment, including unsuccessful contracts. For 11 strata and four controls it verifies paired replacement gains and losses, acquisition and expected lifecycle costs, saving ratios and 88 paired cost intervals. The divisor is 22 for the two main controls and one for exploratory comparisons. The summary retains the full population, the 160 constrained feasible contracts and the 320 supported contracts. The supported stratum includes both control-law cells and the two high-allowance baseline-shift and mixture-shift cells. These are overlapping summaries. Costs use normalized simulation units.
- **Four active MPTCP paths.** The check verifies the renewal cost identities for 280 jobs, including 40 immediate baselines. It recomputes 88 endpoint contrasts and four replacement discordance comparisons for the 240 investigating jobs. The divisor is four per endpoint. The summary retains acquisition and complete-job seconds with and without renewal and secondary-path acquisition bytes. With the smaller allowance of 96, no method replaced the incumbent. With 6,144 all three did so in every block and acquisition-time contrasts included zero. One virtualized host supplied the paths.
- **GPU qualification.** The check reconstructs total charges from five cost components, verifies service response counts and compares the recorded outcome vectors in 384 workflows. It matches all 18 comparisons. Six settings reuse the same 16 blocks. The primary setting has risk limit 0.35 and 256 optional calls. The divisor is three there and 18 for the other settings, matching the archived intervals. The charged seconds reflect a common execution stream with attributed costs. In the primary setting each method replaced the incumbent in 2 of 16 blocks and passed 382 of 512 validation requests. Against the budget-aware marginal control the observed 1.664% saving and 6.929-second reduction fall below the original promotion requirements of 5% and 10 seconds. The favorable adjusted interval on the difference does not change that historical result.
