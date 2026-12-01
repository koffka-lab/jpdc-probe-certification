# Terminal-check correction and reporting clarification

This post-confirmation correction does not change the frozen acquisition observations, controller v2, generating laws, or primary matched-policy comparisons. The manuscript reports 9600 workflows across four methods through 2048 contexts.

## Implemented correction

`code/scalable_acquisition_v3.py` separately versions the localized repair. Optional acquisition is limited to **300 batches**, independently of the resource cap and the source optimizer's 64-iteration numerical bound. The bound limits adaptive checkpoint work; reaching it does not demonstrate target infeasibility. After the last permitted batch the repaired controller evaluates the ordinary protected risk-and-repayment gate, records the terminal checkpoint, and charges actual elapsed controller work before a final repayment check. The existing fallback and error allocations are retained.

The frozen implementation returned after its last batch without that ordinary final check. Of the 9600 reported workflows, 64 ended at the iteration limit: 37 variance probe, 17 plausible-direct variance, and 10 exact-target direct. All were in the heterogeneous environment. `terminal_reasons.csv` reports this outcome separately from budget exhaustion, economic futility and target exclusion.

## Verification and timing boundary

All running confidence intersections were reconstructed from the retained batch observations for all 64 affected records. None passed the terminal replacement gate. Thus replacement outcomes and primary comparisons are unchanged. The verifier checks the original freeze hashes, and `final_checks.csv` records each affected raw-file hash and reconstructed bounds.

The diagnostic timed only the terminal-gate helper after reconstruction: 0.015464858 seconds summed across 64 checks, with a maximum of 0.002101297 seconds. These are fresh diagnostic measurements, not replacement timings for the frozen experiment. They exclude reconstruction and additional trace bookkeeping. A new execution of v3 charges all elapsed processing. We do not assert that a fully rerun campaign would have identical measured costs.

Targeted regression checks cover final-batch replacement, zero-batch fallback, risk rejection, repayment rejection, exact-target evidence and processing-cost charging.

## Reproduction

Start with the complete current-study archive from release [v1.2.0-jpdc](https://github.com/koffka-lab/jpdc-probe-certification/releases/tag/v1.2.0-jpdc) and apply its manuscript analysis update, following the main README. In the extracted `JPDC_Supplement` directory, overlay the three code files listed in `TERMINAL_CHECK_SHA256SUMS.txt` from this repository. Preserve v2 and all raw observations. With the existing numerical dependencies installed, run:

```bash
python3 code/test_terminal_check.py
python3 code/verify_terminal_revision.py
```

The replay creates `results/scaling/terminal_revision/`. The semantic results and raw hashes should match; diagnostic timings depend on the host. The committed diagnostic outputs are covered by `TERMINAL_CHECK_SHA256SUMS.txt`.

## Interpretation retained in the manuscript

Success at 15,360,000 remaining deployment rounds and failure at three smaller tested horizons do not identify a minimum viable lifetime. Horizon and optional acquisition allowance vary together. At illustrative rates of 100 and 1000 rounds per second, this horizon would span about 42.7 and 4.27 hours after acquisition; neither rate nor law stability for that duration is established by these experiments.

The four-method presentation retains the original conservative 24-cost-contrast and 40-success-cell allocations. Its eight probe-versus-direct cost contrasts use the original two-sided critical quantile 1 - 0.05/48 with 79 degrees of freedom. Its 24 nonreactive success cells retain one-sided error 0.05/40 each. No error budget is reclaimed after narrowing the presentation. The 80/80 simultaneous success lower bound is approximately 0.91984; baseline admission, replacement success, and policy coverage risk remain separate quantities.

The supported advantage is from experimental-source capability within the protected acquisition workflow. It is not a claim of a new variance allocation principle, general mathematical theory, or superiority over an unrestricted auditor with the same source access. Physical break-even extrapolations remain distinct from measured short-job savings and from normalized-deadline repayment.
