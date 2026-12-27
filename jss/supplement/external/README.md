# External measurements of three CPython releases

The [Faster CPython benchmark archive](https://github.com/faster-cpython/benchmarking-public/tree/4f8f80bf1d1905412375263501921b977c225001/results) records runs performed outside this study. The analysis is retrospective. It evaluates whether an average across the tested platforms could conceal a larger share of slower workloads on a particular platform. The measurements describe the benchmark archive. The separate transfer study below estimates stopping costs by resampling that archive. Neither study measures deployed traffic or attributes differences causally to changing Python versions.

## Scope and evidence

Use the default configuration of each of the first three stable CPython 3.13 releases. The archive has six runner configurations common to these releases. The release directory links contain the upstream run metadata.

* [3.13.0](https://github.com/faster-cpython/benchmarking-public/tree/4f8f80bf1d1905412375263501921b977c225001/results/bm-20241007-3.13.0-60403a5)
* [3.13.1](https://github.com/faster-cpython/benchmarking-public/tree/4f8f80bf1d1905412375263501921b977c225001/results/bm-20241203-3.13.1-0671451)
* [3.13.2](https://github.com/faster-cpython/benchmarking-public/tree/4f8f80bf1d1905412375263501921b977c225001/results/bm-20250204-3.13.2-4f8bb39)

Every JSON file identifies pyperformance 1.11.0, pyperf 2.8.1 and benchmark hash `212362`. The runners are Linux AArch64 (arminc), Linux x86-64 (linux and pythonperf2), macOS ARM64 (darwin) and Windows (pythonperf1 and pythonperf1_win32). Windows AMD64 and x86 share a hostname. H1 through H5 identify distinct archive hostnames. A shared hostname does not ensure identical hardware or background load.

| File | Contents |
| --- | --- |
| sources.csv | Eighteen immutable source URLs, CPython commit prefixes, host labels, platform strings and SHA-256 hashes of the full JSON files |
| timing.csv | Numeric summaries of all 1,837 release, configuration and benchmark cells using 115,260 recorded timing values, in seconds |
| summary.csv | Workload counts, counts exceeding thresholds and equally weighted geometric mean ratios |
| verify.py | Offline reproduction and optional checks against the original JSONs |
| results.tex | Article text for the external comparison |

## Computation

Pool each benchmark's measured `runs[].values` across its runs in one JSON file. Exclude warm-up values and calibration runs with no measured values. Calculate the arithmetic mean and median, then retain 14 significant digits in seconds. Timing repeats are nested measurements. They do not count as distinct releases. Keep the intersection of the benchmark names across all 18 sources, giving 99 of 111 unique names and 1,782 matched cells. This rule avoids filtering on the magnitude or significance of a speed difference.

Within each runner and common benchmark, divide the newer summary by the earlier one. Count ratios strictly above 1.05, 1.10 and 1.20 as illustrative cost increases. These thresholds have no official release-policy status. Use equal weight per workload and runner combination for the aggregate counts and geometric mean. The resulting means can differ from the archive's own summaries because the matched workloads, weighting and inclusion criteria can differ. The two adjacent comparisons and the endpoint comparison share measurements. No significance test or deployment-population inference is made.

For CPython 3.13.1 to 3.13.2 the aggregate fraction of mean-time increases over 5% was 18/594. The fraction on Windows x86 was 8/99. A common ceiling between these two proportions would give different descriptive decisions. A higher cutoff also matters. Only five mean-time ratios exceeded 1.10, and two exceeded 1.20. Restricting to exact matches on operating system platform strings for this transition retained only arminc and pythonperf2. All five ratios above 1.10 disappeared. Platform, interpreter build, measurement date and unobserved environmental effects can all influence the results.

## Reproduce

Run `python3 verify.py` from this directory with standard-library Python 3.12. This verifies the counts and recomputes every row of summary.csv from timing.csv offline. For an independent extraction from the upstream measurements, save the 18 JSON files linked in sources.csv in one directory with the original basenames. The following optional commands download only data from the pinned public archive and verify complete input hashes before re-extraction. They require network access for the download.

```sh
python3 - <<'PY'
from pathlib import Path
from urllib.request import urlopen
import csv
from verify import PREFIX
folder = Path('cpython-source')
folder.mkdir(exist_ok=False)
with open('sources.csv', newline='') as f:
    for row in csv.DictReader(f):
        url = row['url']
        if not url.startswith(PREFIX):
            raise ValueError(url)
        with urlopen(url, timeout=60) as response:
            (folder / url.rsplit('/', 1)[1]).write_bytes(response.read())
PY
python3 verify.py --raw cpython-source
```

A source check against all 18 full upstream files was performed during preparation. The measurements are independent of the local database experiments.

## Conditional resampling of the switch

After inspecting the CPython archive summaries, we fixed the [transfer design](TRANSFER.md) and saved its local digest alongside the input file hashes in TRANSFER.sha256. Run `python3 transfer.py` to repeat this additional CPU study and verify the saved tables and traces. It requires NumPy and SciPy as specified in the parent directory. Running with `--save` instead re-creates the three result files. It takes about four seconds on the study host.

The adjacent releases define two fixed binary arrays of shape 6 by 99. A one indicates a workload whose mean time rose more than 5%. Draws are independent with replacement within each configuration. Exact population risks are therefore available by counting the ones. All configurations satisfy the example local criterion, and both equal mixtures satisfy the aggregate criterion. These risks are specific to the fixed panel, slowdown cutoff and choice of sampling weights. The simulated calls count lookups of binary outcomes. They are not elapsed seconds or new benchmark measurements. The same timing values determine both transitions, and the same random draws are used for both. Repeated blocks are independent conditional on these two populations.

The comparator stays with the pre-drawn routing path. The switch freezes the first passing pooled bound and targets the unresolved configuration with the largest retained upper bound. Local checks occur at every observation. The pool is examined at 16-call checkpoints. The time-uniform component bounds use the same split of error as in the direct control. A final partial batch costs a full batch. Exact futility screens at batch boundaries assume only successes from then on. The direct control uses every remaining fixed route position. The switch credits route positions up to the first possible pooled pass and fills the remaining local requirements by targeting. The unscreened switch checks only qualification and available budget.

Both policies stop executing at the first joint approval. Once the pool passes, the remaining local checks can finish on any call. The implementation independently verifies every decision against first crossing times from threshold tests computed without root finding. For each successful path it checks the exact stopping call, rounded bill and all six final runner counts. For failed direct paths it identifies the first boundary at which even success on every remaining routed call misses one or more requirements. There were no failed switch paths. The screened and unscreened switch traces coincided exactly.

The initial direct implementation finished its last paid batch. Removing those lookups at the 768-call cap shortens 234 and 203 direct paths by 1,747 and 1,573 lookups in total for the two transitions. All decisions and bills are unchanged. Reconstruct these totals from the number of positive differences and the sum of differences between direct billed and actual calls. Each difference is at most 15.

* **transfer.npz** holds the array trace with shape (256, 2, 3, 3, 9). The axes are paired block, transition in chronological release order, call budget (384, 768, 1536), policy (direct, switch, unscreened switch), and field (approval, billed calls, actual lookups, then six configuration counts in alphabetical runner order). The seed is 93172000 plus the zero-based block index.
* **transfer.csv** gives means, totals, approved counts, nearest-rank 95th percentiles, average of the 13 largest bills and total bills on failed decisions.
* **paired.csv** compares the screened switch with each control. Gain is the approval indicator difference and saved is control bill minus switch bill. The accompanying intervals are unadjusted paired 95% Student intervals over 256 conditional simulation blocks. They describe Monte Carlo variation for the fixed archive only. A zero-width interval reflects a constant observed difference. The remaining columns count approvals gained and lost, lower and higher bills, and higher bills when both methods failed.
* **transfer.tex** is the article subsection on this sensitivity study.

Run `python3 cache_check.py` to verify the post hoc pricing sensitivity in cache.csv. Each first visit to an observed (configuration, benchmark) pair costs one unit. Repeated draws are free. The script checks cumulative counts of first visits against explicit sets of pairs from the executed prefixes. Budgets, stopping and observations stay unchanged. The frame has 594 distinct pairs. A complete census is another option if each label is fixed and every pair is accessible.
