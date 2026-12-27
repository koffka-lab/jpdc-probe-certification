# Replication guide

**When should testing stop? Cost-aware qualification of software service replacements**  
Koffka Khan · The University of the West Indies, St. Augustine

## Main comparisons

* [Shared budgets, matched policies and WebP](decision/README.md) contains the prospective design, 122,880 audited proposal records, a second 122,880-record replay without future routing information, prepaid and metered examples, layout omissions, policy comparisons, net values and a power calculation.
* [Targeting before a pooled pass](flexible/README.md) compares exact decisions on 40 two-endpoint designs and derives an exploratory counterexample.
* [Reliability of the evidence](stress/README.md) measures simultaneous coverage, cost and unsafe qualifications in 16 known-risk scenarios.

The default command replays the empirical study from the recorded populations. For a fresh WebP measurement, install scikit-learn 1.8.0 and add --webp followed by the three library paths listed in [the codec guide](decision/README_codec.md). Omitting paths after --webp uses the locations in the measurement environment. Use only trusted copies of the listed dependencies. The live check validates hashes and compares every score. The optional live checks can be combined in one run.

## Versioned release studies

* [Application releases](releases/README.md) covers four SQLite builds, eight index layouts, the matched control that reserves local test minima, all fixed allocations, and the switch from pooled to targeted testing.
* [Query planner](planner/README.md) compares three further SQL operations under unrestricted query planning.
* [External benchmark panel](external/README.md) documents the CPython measurements, conditional simulation and caching sensitivity. Direct tests and switched tests use identical error budgets and local inspection times.

The default pipeline rebuilds and checks the versioned statistical experiments against stored observations. It independently verifies the SQL work and answers, the original and switched gate results, and the external timing summaries. The 800,000 additional simulated histories use probabilities from eight measured layouts. They supply no new field observations.

To run the database queries against the four original SQLite builds, add --libraries followed by their four local paths in the order listed in releases/README.md. For the optional re-extraction of 18 external JSON files use --cpython-raw followed by their folder. Both options can be combined with --legacy. The standard run requires no special database libraries or external files. Fresh controller timings are written to the output root. Stored timings are used for exact reproduction of the reported cost conversions.

## CPU reproduction

Use Linux, Python 3.12 and a C++17 compiler called g++. A Python requirements file records the tested versions. The software runs locally without a network connection after dependencies and the desired archives are present. The main run checks the saved inputs, executes both services in a temporary directory, rebuilds the code, regenerates the simulation grids and runs the independent checks. No GPU, generated model code or privileged network setup is used. By default five processes simulate queues. Set JSS_PROCESSES=1 for a serial run. Do not use optimized Python mode, which disables assertions.

```sh
python3 -m pip install -r requirements.txt
python3 reproduce.py --out /tmp/jss-fresh-run
```

Run from the supplement directory. Choose a new path outside this directory, or omit --out to discard the new run after comparison. The script copies the source to the new location and works there. A shorter `python3 reproduce.py --quick` checks the saved results and independent reconstructions and regenerates the release studies while skipping the earlier workload generators. Both commands check the reference hashes first when SHA256SUMS is present.

For the **additional historical comparison**, download the three ZIPs linked in [legacy/README.md](legacy/README.md) into one folder. Then run the following command with that folder's actual path.

```sh
python3 reproduce.py --legacy /path/to/archives --out /tmp/jss-with-archives
```

The earlier GPU generation and kernel Multipath TCP transfers are historical measurements. The CPU check recalculates 194 statistical contrasts from the source ledgers. It does not execute archived programs or re-create hardware observations. No historical data are used to fit the new experiments.

## Study map

| Question | Implementation | Evidence |
| --- | --- | --- |
| Arbitrary action counts and unequal charges | engine.cpp, verify.py | results/gap.csv, verification.json, price.csv |
| Optimal value when the failure law is known | oracle/oracle.py | oracle/oracle.csv, conditional probabilities and costs from integer recursion |
| Paired qualification yield and cost | experiment.py, analyze.py | results/blocks.npz, grid.csv, contrasts.csv, by_action_count.csv |
| Adaptive comparison added in review | adaptive.py | results/adaptive.csv, adaptive.npz, adaptive_services.csv |
| Independent primary and direct reconstructions | primary_audit.py, direct_audit.py | results/primary_audit.json, direct_audit.json |
| Several traffic splits | robust/multi.py, robust/verify.py | robust/summary.csv, differences.csv, blocks.npz |
| Executable services | cases/measure.py, cases/verify.py, analyze.py | cases/observations.csv.gz, fallback.csv, run.json and results/contexts.csv, services.csv, service_totals.csv |
| Break-even and execution overhead | analyze.py, lifetime.py | results/renewal.csv, timing.csv, overhead.csv, lifetime.csv |
| Lost downstream qualification | verify.py | results/witness.csv, block seed 31415922, warm, cap 80, share 0.25 |
| Figures | plots.py | ../figures/portfolio.pdf, services.pdf, economics.pdf |
| Historical comparison | legacy/recheck.py | legacy/summary.csv |

See [DESIGN.md](DESIGN.md) for the [public design note](https://github.com/koffka-lab/jpdc-probe-certification/blob/7a722299ab8369e41cc62962ea1786db607e3d17/jss/supplement/DESIGN.md). The code was written after the design note. This is a design record for the primary simulation only. There were no excluded portfolio seeds. The adaptive marginal comparison, multiple-mixture design, price diagnostic and use of a disjoint set of measured requests for amortization are secondary. The initial 240-call multi-target design was replaced with 480 after a divisibility check prevented execution. This is documented in robust/DESIGN.md. No formerly observed primary result was replaced.

## Array and table conventions

The compressed NumPy file results/blocks.npz has axes in this order.

* **trace** has shape (300, 2, 3, 4, 9, 12, 4). Select block, prior flag, cap index, shared fraction index, method, request and field. The fields are new tokens charged, batches run, pass flag and initial allowance in tokens. The **caps**, **shares** and **names** arrays define the index order. The cap is in units of 16 tokens. The starting balance equals 12 times the token cap times the shared fraction.
* **parameters** has shape (300, 12, 9). The columns give action count, base-risk class, true mixture risk, full renewal charge and five action rates. Padding beyond the action count is -1. Block index i uses seed 31415900+i. Within every request the same indexed action streams feed all counterfactuals. The direct stream draws individual actions at the target proportions and reads the next unused observation from that action. Actions are regenerated from the recorded seed. The warm pooled policies discard balanced prior batches. The renewal table therefore excludes them.
* **results/adaptive.npz** omits the method axis and stores the matched adaptive marginal sensitivity. Shared comparisons are paired at the block level. In contrasts.csv positive yield and negative cost differences favour the first method. The flags won, tied and lost at the block level are distinct from individual request gains and losses. The grids share blocks. Descriptive confidence intervals outside the primary contrast do not give simultaneous coverage.
* **robust/blocks.npz** uses separate, independent simulation blocks. Its own [documentation](robust/README.md) specifies its axes. It should not be merged with the main data.
* **results/services.csv** charges both contexts. Each case replays a unique next input within its context per call and selects only one recorded action outcome from that input. The same inputs can be reused in other methods or conditions. The optional release allowance never exceeds 3,072 requests per context. The final 1,024 are used for a separate mean time calculation. Test credits, calls, measured microseconds and seconds in older studies are different units.

## Checks and limitations

The joint and marginal engines use retained upper endpoints. The marginal method grants all other actions the entire remaining allowance separately. The guarded variant uses a zero floor after four batches. The full order method assumes the prescribed suffix stays fixed. Adaptive selection uses weighted retained width divided by price. No methods are labelled as exact reproductions of other test-selection systems. No maximum likelihood parameter fitted to the evaluated contracts determines a stopping threshold.

The exact small benchmark has different test sizes, prior records, prices, and a known-law oracle. The queue yields measure pass decisions under the experimental gates, not expected monetary profit. Check [oracle/README.md](oracle/README.md), [cases/README.md](cases/README.md), [robust/README.md](robust/README.md) and [legacy/README.md](legacy/README.md) before reusing results.

The pipeline compares the arrays exactly, the numeric CSV files with tight numerical tolerances, and independently reconstructed endpoint and decision checks. Controller times and their price conversions depend on the host, so timing.csv and overhead.csv are regenerated but excluded from byte comparison. The lifetime table uses the original measured times to keep the published calculation reproducible. Separate full functional replay compares hashes excluding elapsed times. Changes of zlib implementation can change compressed lengths. A fresh run uses the native code compiler for the local platform, with no precompiled shared library supplied. The plots use the numerical result tables and are regenerated as vector PDFs.
