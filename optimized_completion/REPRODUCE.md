# Reproducing joint certificate completion

The primary study was frozen at commit `3ca649945e09337aeddc0cfdbea6369b85be7f7c`. The failed hybrid 1024-context follow-up was frozen at `04705501db41702729f4d680193dfb762a3920e0`. The final pure-rule confirmation was frozen at `ffe828c42b462527ff1d60081a288196751a1c20`. The latter range was chosen after inspecting the larger-context diagnostic. The three JSON freeze manifests identify the exact source versions. No decisions or outcome seeds were changed after their respective freezes.

Use Python 3 with NumPy, SciPy and pandas. Matplotlib is needed only for presentation figures. Run commands from this directory. The experiment scripts set BLAS thread counts to one. Run live workflows serially on an otherwise idle machine because the computation-inclusive endpoint records elapsed controller time. Fresh executions reproduce action streams and decisions unless a machine-dependent processing charge changes the repayment gate; they do not reproduce identical timing values.

## Inspect the recorded experiments

Extract all `Primary_Records_*.zip`, `Followup_1024_Records_*.zip`, `Pure_1024_Records_*.zip` and `Boundary_Records_*.zip` parts into this directory. Each archive contains disjoint complete contract files; these are ordinary ZIP archives, not split ZIP volumes. They create `records/`, `records_1024/`, `pure_records_1024/` and `scaling_records/`, respectively. Check `ARTIFACT_SHA256SUMS.txt` before extracting.

Extract `Analysis_Tables.zip` for the complete published analysis tables, or regenerate them with the following commands.

Run:

```bash
python mathematical_checks.py
python analyze.py
python analyze.py --scaling
python analyze_1024.py
python analyze_pure_1024.py
python validate.py
python validate.py --scaling
python validate_1024.py
python validate_pure_prefix.py
python operational_accounting.py
python selection_sensitivity.py
```

The analyses include every recorded contract, including unsuccessful admission, failed investigation, threshold abandonment and resource exhaustion. The validation scripts reconstruct allocations, observation charges, confidence updates, decisions, shared observation prefixes and a deterministic subsample of independently regenerated observations. Mathematical checks use exhaustive small integer grids and independent scalar roots. A finite verification suite is not a proof of mathematical priority or physical transfer.

The frozen primary analysis uses 33 simultaneous cost contrasts per endpoint. The independently frozen hybrid and pure follow-ups each use 22. The larger-context diagnostic has descriptive intervals and does not establish the declared high replacement-success requirement. Inspect `analysis/analysis.json`, `analysis_1024/analysis.json`, `pure_analysis_1024/analysis.json`, all contrast CSVs and the validation JSON files for criteria and unfavorable outcomes.

## Regenerate acquisitions

Use a separate clean copy without the corresponding recorded-output directory. Scripts refuse to overwrite acquired outcomes. This preserves the published data and prevents selective replacement of failed seeds.

```bash
python study.py
python study.py --scaling
python study_1024.py
python study_pure_1024.py
```

The primary experiment has 960 independent contracts and eight separately executed workflows per contract. The diagnostic has 256 contracts at 512/2048 contexts and four workflows. The hybrid follow-up has 640 fresh contracts at 1024 contexts and four workflows. It fails the stated success criterion. The final pure-rule confirmation has another 640 independent contracts at 1024 contexts and five workflows. The hybrid follow-up did not change the original controller. The final study removes the empirical threshold and strengthens the priced-marginal comparator in the same way; source allocation, resource allowances, risk requirement, error allocations and repayment condition remain unchanged. Endpoint deduplication is checked for exact equality before its freeze and has no cross-workflow cache.

`records/*.json.gz` stores the environment, execution order, every acquired action/history/failure count, each stopping decision, and measured processing. Source-allocation logic never receives the generating risks. Oracle law values are used only after decisions for expected deployment-cost evaluation. A contract, not a context or acquired observation, is the statistical replicate.

## Development and reporting scope

`Development_Archive.zip` retains six development iterations, tuning and unsuccessful alternatives. They are not independent confirmation populations. `LITERATURE_AND_DEVELOPMENT.md` records which optimization ideas informed development and which were rejected. `LEGACY_SOURCE_DERIVATIONS.tex` retains condensed supporting derivations from the previous manuscript.

The paper's main context range is limited to 1024. The complete larger-context diagnostic remains here as boundary evidence. The range was narrowed after that diagnostic, followed by a fresh pre-outcome-frozen 1024-context experiment; it was not the original campaign's upper limit. No outcomes within the stated range are removed. `source_scope_1024/` contains the narrower display of the earlier source-capability study, retaining its original conservative multiplicity adjustments. Original full campaigns and previous releases remain available.

The new stopping layer has been evaluated in the simulator. Earlier controlled TCP execution tests the underlying acquisition architecture, not physical deployment of the new layer. Nominal cost, expected lifecycle cost, wall time, replacement success and policy coverage risk remain distinct.

The admission-aware accounting removes a common unused deployment charge after failed baseline admission while retaining all failed acquisition. It leaves every frozen paired lifecycle contrast unchanged. The five-study sensitivity is an additional conservative post-design check; it does not change the frozen success criteria.
