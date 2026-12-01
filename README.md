# JPDC certification-acquisition supplement

**Probe-Based Certification for Distributed Participation: Acquisition Costs and Evidence Lifetime**  
Koffka Khan, The University of the West Indies, St. Augustine.  
Version: **v1.1.1-jpdc**, 30 November 2026.

This repository contains research code and supplementary evidence. The manuscript and editorial documents are supplied separately. This minor update adds retrospective postprocessing and presentation corrections, with no new acquisition runs or changes to frozen controllers.

## Download and reproduce

1. From [v1.0.0-jpdc](https://github.com/koffka-lab/jpdc-probe-certification/releases/tag/v1.0.0-jpdc), download `JPDC_Supplement.zip` and `JPDC_Prepared_Data.zip` with their checksums.
2. From [v1.1.1-jpdc](https://github.com/koffka-lab/jpdc-probe-certification/releases/tag/v1.1.1-jpdc), download `JPDC_Revision2_Update.zip` and its checksums.
3. Extract the two base archives and then the update into the same fresh directory. All use `JPDC_Supplement/` as the root. This complete update replaces the v1.1.0 overlay and preserves all original evidence. The original `FILE_SHA256SUMS.txt` applies to the base snapshot; after overlay, use `COMBINED_FILE_SHA256SUMS_v1.1.1.txt` to verify the complete current tree. `REVISION2_FILE_SHA256SUMS.txt` checks the update files.

From that directory, with the dependencies recorded in `requirements.txt` and environment notes:

```bash
python3 reproduce_revision2.py --mode analysis --destination /absolute/new/output --physical
```

This replays stored records and analyses; it does not rerun physical acquisition. Use `--mode full` to regenerate simulator observations, and add `--physical` in full mode only to regenerate the physical benchmark. Full execution is substantial and needs the prepared inputs, multiprocessing, CPU affinity and loopback networking. The physical benchmark runs sequentially on two logical CPUs with deliberately controlled interference. Do not place unrelated jobs on those CPUs. Timing and nominal physical stopping can differ across hosts.

Original v1 analyses remain reproducible using `reproduce_probe.py`. The source snapshot exposes code, protocols and selected summaries; the release archives contain all acquired records. The public pre-outcome freeze for the extension is [006a514f4518040f1520c605b1d04659d6302817](https://github.com/koffka-lab/jpdc-probe-certification/commit/006a514f4518040f1520c605b1d04659d6302817). The frozen controllers were not changed after acquisition began.

## Revision findings and boundaries

- Sixty fresh matched-target blocks compare five protected sequential workflows. At the 20% target, forecast, repair, variance and plausible direct all succeed; exact-target direct succeeds on 59/60. Probing reduces additional nominal waiting by 53.5% relative to plausible direct; the lifecycle reduction including controller time is 0.69%.
- Forecast, repair and variance allocation have identical nominal costs in that favorable matched-target setting. The repair trigger never activates there or at the demanding 25% target. No superiority of the forecasting index is established.
- Thirty separate blocks compare 25, 441 and 1681 candidate sources in both source classes. Paired acquisition costs and target-success outcomes are unchanged. This is resolution sensitivity, not proof of continuous optimality.
- A prespecified 32-setting panel crosses risks, action tariffs, standing evidence and deployment weights. Its 7680 endpoints share twenty seed blocks; they are not independent replications. Repair redirects 6884 batches, increases spending and does not improve target-success counts relative to forecast. It is retained as an unsuccessful extension.
- With variance allocation fixed, economic-gate ablation shows the effect of requiring expected repayment and stopping economically futile investigation. The two gates are changed jointly, so the comparison does not identify their separate causal benefits. The gate does not guarantee realized repayment or make the allocator universally optimal. Short-horizon investigation remains unfavorable on average in the tested panel.
- Twelve fresh physical blocks cross idle and controlled CPU contention, using actual nine-worker TCP/HAR execution and fresh condition-specific baselines. The physical analysis retains failed replacements and reports complete-loop wall-time break-even with block uncertainty. Idle replacement succeeds on all twelve blocks and gives a probe/variance break-even near 4200 rounds; under contention, mean estimated costs still favor reactive at 60000 rounds. It does not claim a measured 60000-round deployment, a WAN benchmark or production reliability.
- The mathematical tools are established confidence sequences, information bounds and cost-aware allocation. The contribution is the acquisition architecture and its operating limits. Baseline admission, target replacement, expected repayment and physical reliability are distinct claims.

`REVISION2_README.md` gives detailed accounting and reproduction boundaries. Configuration identity and expiry guards are necessary bookkeeping, not proof of audit-to-deployment law transfer. All unfavorable experiments and failed acquisitions are retained.

## Minor-revision analyses

`code/minor_revision_analysis.py` reproduces the terminal-outcome and repayment-event decomposition from 2560 existing variance/ungated endpoints. Repayment rejection is a nonexclusive checkpoint event, not a terminal reason. All eight gated risk-passing, repayment-failing endpoints at 6000 rounds immediately stop for futility. Ten ungated endpoints return risk-only replacements without passing repayment. At 60000 rounds neither workflow has these checkpoint events. Full costs and outcomes remain in the public CSVs.

Across twelve paired idle execution blocks, probe-capable variance minus direct acquisition cost (including measured controller processing) is -4.4199 seconds, with descriptive paired bootstrap 95% interval [-6.6416, -2.4817]. This is retrospective postprocessing, not a new frozen primary contrast. Physical break-even is a ratio of mean acquisition expenditure to mean successful-replacement-weighted saving, not a per-contract guarantee.

The context-weight factor leaves the target's true mean saving unchanged because the two contexts share missing probabilities and action tariffs. It can affect estimated uncertainty and decisions but does not test general rare-context economic disadvantages.

## Attribution

`DATA_ATTRIBUTION.md` identifies public benchmark sources and their terms. Original providers retain their rights; this repository grants no additional rights to third-party data. Questions: koffka.khan@sta.uwi.edu.
