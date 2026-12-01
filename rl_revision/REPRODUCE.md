# Reproduce structural and secondary learned stopping

The existing manuscript and frozen campaigns remain available. This extension adds two certificate-specific structural results and a frozen simulator comparison of learned and simpler stopping rules. It does not restore the removed rollout formulation.

## Data and code

Download `RL_Study_Data.zip` from this directory and extract it in the root of the existing `JPDC_Supplement` installation. The archive contains the `rl_revision` directory with the frozen policy, all 384 production training/validation records, all 272 independent confirmation records, code, results and checksums. The existing `code/scalable_acquisition_v3.py` is required; its dependency hash is listed in the manifest. Install `RL_REQUIREMENTS.txt` in a compatible Python environment. Verify the archive's SHA256 against `RL_Study_Data.sha256` before extraction.

From the supplement root:

```bash
python3 rl_revision/test_structural.py
python3 rl_revision/analyze.py
```

The analysis verifies the publicly frozen source and model hashes. It regenerates all 1904 reported workflow outcomes, the three-stratum summaries and all 18 reported paired cost contrasts, retaining the original 21-contrast adjustment. Timings are the retained actual measurements, not fresh synthetic substitutes. A fresh confirmation run can be made after moving the existing confirmation directory aside; its observations follow the frozen seeds but measured costs can differ with hardware and load. To retrain, reproduce the 384 training contracts with prototype.py using seeds 5000 onward and the training_corrected output directory, then run train_final.py. Retraining overwrites learned weights, so do it in a separate extraction to preserve the frozen model for analysis.

## Accounting correction

The unscreened fitted-stopping ablation also uses the completion count as a feature. Its initial prefix evaluator omitted the measured count-construction time from that ablation's ledger. The analysis adds that retained time and verifies that no replacement changes. The main screened method already charged this work and is unaffected. `learn_v2.py` implements the corrected charge for new executions. Frozen `learn.py`, the model and original acquired records are preserved; this correction does not tune any policy or use a new experimental population.

The 53.383-second production offline charge includes final training-data generation, fitting and threshold selection. Both RL variants are each charged this entire amount over 272 uses. Non-RL controls receive free tuning, favoring those controls. The archive also retains development logs and outcomes in a separate directory; these engineering prototypes do not enter confirmation or deployment-training amortization.

## Main findings and scope

Screened fitted stopping saves 9400.2 normalized units per mixed contract relative to variance probing after the declared training charge; the 21-contrast-adjusted interval is [-14938.9,-3861.5]. It returns 46 replacements against 47, so this is an unconditional economic comparison with one lost replacement. All methods retain the admitted reactive fallback. The tuned risk-threshold control returns 47 and its adjusted contrast with screened RL includes zero. All 80 favorable and all 32 scale-transfer cases replace under both RL and variance, but learning adds cost in these strata. Only the 80-case favorable success bound supports the declared .90 requirement under the 24-cell allocation.

The completion theorem excludes future shared-cell certificates on the simultaneous confidence event by charging still-unavoidable observations. It is not valid for a separate direct-target test. The C log C cold-probe floor is exact in a risk-only, known-baseline special case of the chosen certificate; it is not a universal information lower bound. Neither theorem gives a general learned-controller regret or replacement-success guarantee. No physical RL experiment was conducted.

## Reporting scope

The final report includes seven workflows and all 272 contracts. One ancillary comparator from the broader frozen design is not reported. All original raw records remain archived. The original 21-contrast and 24-cell statistical allocations remain conservatively unchanged.

## Structural reporting overlay

The manuscript now centers the no-training structural screen. See [the revision note](../structural_revision/REVISION.md) and [comparison script](../structural_revision/compare_structural.py) for the added paired summaries. Download the script into `structural_revision/` beside this directory and run it after `analyze.py`. This overlay leaves the frozen archive, policy, raw records and original analyses unchanged. New structural intervals are explicitly retrospective; the learned comparison and its limitations remain retained.
