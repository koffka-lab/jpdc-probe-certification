# Revision-2 evidence and reproduction

This extension separates experimental-source capability from allocation quality and from the economic stopping wrapper. Its public pre-outcome freeze commit is `006a514f4518040f1520c605b1d04659d6302817`. The acquisition controllers were not changed after that freeze.

Download the v1.0.0-jpdc base supplement and prepared inputs, then extract the v1.1.1-jpdc update over their common `JPDC_Supplement/` directory. The update preserves all v1 evidence and adds `results/revision2/`, new code, protocols and analysis. Review `REVISION2_PROTOCOL.md` for seed blocks, source resolution, environmental factors, multiplicity and accounting. The historical v1 main algorithm is not relabelled as a new result.

Run in a fresh destination:

```
python3 reproduce_revision2.py --mode analysis --destination /absolute/new/output --physical
```

To regenerate simulator observations, use `--mode full`. Add `--physical` only to run the actual nine-worker TCP benchmark. That benchmark is sequential, uses two logical CPUs with explicit affinity, and crosses idle and a competing CPU process. Run it without unrelated jobs on those CPUs. Timing, and therefore nominal physical stopping, can change across hosts. Full reproduction can take substantial time. The Python environment and prior dependencies are recorded in the base release.

`results/revision2/analysis/` contains endpoint summaries, paired contrasts, environment-level tables, expiry sensitivity, observed physical break-even, and validation. Costs include failures. The primary matched comparison has 60 independent blocks; the environmental panel has 20 independent blocks shared across 32 parameter settings and two horizons, not 7680 independent observations. Physical cells are twelve paired blocks per condition.

The ceiling-repair rule is an unsuccessful algorithmic extension in the tested panel: it increases spending without improving target-success counts. It is retained for reproducibility, not recommended as a better default. Conventional variance allocation matches the favorable matched-target acquisition result. Economic-gate ablation evaluates their combined change; it does not isolate either gate's separate causal effect.

The companion `code/evidence_compatibility.py` implements configuration and expiry checks, separately tested after the acquisition freeze. This interface was not inserted retroactively into recorded controllers. Matching metadata and an unexpired user-supplied lifetime are not proof of audit-to-deployment law transfer. Physical certificates and break-even extrapolations remain nominal.

Analysis uses complete deployment-loop wall time, including model updates and round-management overhead, for physical break-even; inner-round timing is retained separately. The recorded controller field `cpu` is elapsed processing time outside provider calls, not process CPU time. Final process teardown is not part of the measured decision ledger and remains additional. The frozen protocol's paired bootstrap is used for the target-success contrast (degenerate at zero in this dataset); continuous cost contrasts use paired Student intervals. These are postprocessing clarifications, with no changes to frozen controllers or acquired observations.

For the reusable configuration interface, `transport` must describe both congestion-control and socket-buffer settings (it may be a dictionary). The identity guard hashes nested values. Omitting a material runtime setting from supplied metadata does not make its reuse valid.

The physical controller retains the normalized-deadline economic gate. Wall-time break-even is a separate measured analysis, not an online wall-time repayment guarantee.

## Minor-revision postprocessing

The v1.1.1 update adds `code/minor_revision_analysis.py` without changing frozen controllers or acquired observations. It reconstructs exclusive terminal outcomes and nonexclusive risk-passing/repayment-failing checkpoint events from all 2560 variance/ungated endpoints. `minor_terminal_breakdown.csv` reports counts, optional and full acquisition expenditure, controller costs and replacement outcomes. `minor_repayment_events.csv` records overlapping repayment events and subsequent expenditure. These descriptive records cannot identify separate causal effects of the jointly ablated gates.

The idle physical contrast uses all twelve paired blocks and includes optional audit plus measured controller time; common baseline and initialization cancel. Probe-capable variance minus direct is -4.4199 seconds (descriptive paired bootstrap 95% interval -6.6416 to -2.4817). The analysis reports paired Student sensitivity and the secondary inactive-repair contrast, without relabelling either as a frozen primary test. Whole-block percentile bootstrap uses 20000 resamples, seed 94703. The main physical crossing remains a ratio of mean cost to mean success-weighted saving, not an individual-contract guarantee.

The context-weight factor leaves true mean saving unchanged because missing probabilities and tariffs are equal across contexts. It can change estimated uncertainty and decisions; this stratified panel is not a general test of rare-context economic disadvantage. All new analyses are automatically replayed by `reproduce_revision2.py`; no new experimental population is claimed. This full update replaces the v1.1.0 overlay and requires only the v1.0.0 base archives.
