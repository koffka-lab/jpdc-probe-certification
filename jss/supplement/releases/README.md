# Versioned release testing on CPU

The study compares evidence rules for a trip reporting service under real SQLite binaries and controlled application configurations. It does not measure a production rollout. The application thresholds and workloads are study choices. The companion [planner diagnostic](../planner/) evaluates a different set of queries. A separate [CPython analysis](../external/) uses measurements made by an independent project.

## Reproduce

From the supplement directory run `python3 reproduce.py --quick`. This builds the release controllers, regenerates all three numerical comparisons, and checks the saved SQL counters, answers, raw policy traces, external studies and summary tables offline. Running without --quick also regenerates the older simulated queues and repeats the two original software workloads. Work is performed on temporary copies. Use Python 3.12 with the parent requirements.txt, a C++17 compiler and assertions enabled.

To actually run the database queries, supply the four shared libraries below in order. From this directory use:

```sh
python3 measure.py --libraries "$SQLITE_336" "$SQLITE_346" "$SQLITE_347" "$SQLITE_351" --out /tmp/new-sql-trial
```

To repeat the entire study including these queries and the second planner diagnostic, from the parent directory add the same --libraries option to reproduce.py. The latter program also accepts --cpython-raw for the original external JSON files and --legacy for the earlier ZIPs. Use new paths for outputs.

| Version | Distribution used | C symbol prefix |
|---|---|---|
| 3.36.0 | VTK 9.3, libvtksqlite-9.3.so | vtksqlite_sqlite3_ |
| 3.46.1 | Debian system libsqlite3.so.0.8.6 | sqlite3_ |
| 3.47.2 | VTK 9.6 in 3D Slicer 5.12.4, libvtksqlite-9.6.so.9.6 | vtksqlite_sqlite3_ |
| 3.51.2 | 3D Slicer 5.12.4 Python 3.12 SQLite extension | sqlite3_ |

Source IDs, compile options and SHA-256 binary digests are in builds.json. Only load trusted libraries. The libraries are external dependencies. The last was loaded through its exported SQLite C symbols in CPython 3.12. The primary script allows equal-version alternatives and compares the resulting counters and errors. The companion planner check requires the original binary digests, as plan choice can depend on build settings. The offline and independent checks need none of these four binaries.

## Inputs and queries

[Seaborn example data](https://github.com/mwaskom/seaborn-data/blob/master/taxis.csv) supplied taxis.csv, Git blob ded045b462d361b8a0e5ddcdd6c3361cce4ddab4, SHA-256 08d6d71784dbaa2651fee37fc03389754194c05d72d2d19cbc2c799dea6ac09d. The included inputs.npz holds only a six-column integer transformation. Pass --input taxis.csv to measure.py to regenerate it from that original. The columns are pickup and dropoff seconds from March 1, 2019, green taxi indicator, fare and total in cents, and hundredths of a distance unit. No location fields enter the computations.

The table has 6,433 rows. There are 2,796 calibration and 3,395 evaluation pickup records including repeated timestamps. Each query uses a half-open historical interval with strict upper limit. Index bits 0, 1 and 2 indicate covering indexes for A, B and C. Candidate number equals 8 times the zero-based build index plus the layout bitmask. All 32 candidates were executed. The first 8,388 calibration queries set work limits. All 325,920 evaluation queries agreed with the independent sums. The four build-specific indicator arrays matched across layouts, leaving eight distinct outcomes. Repeated requests count as trials drawn with replacement under a fixed empirical law. The controller cannot see outcomes past its selected prefixes.

* calibration.npz contains steps, elapsed nanoseconds, error flags and limits. census.npz contains steps and wrong-answer indicators on axes (32, 3, 3395), the random execution order, and reference aggregates. time_0.npz through time_3.npz contain ns on axes (8, 3, 3395). Clock times include the binding, execution, result fetch and reset. Data loading and index building are excluded.
* audit.py --all recalculates each answer by direct masks and sums, verifies the empirical counter identity on this panel and independently reconstructs both adaptive stopping rules for all 256 blocks. The identity found after measurement describes these queries only.
* [PLAN.md](PLAN.md) was [committed before execution](https://github.com/koffka-lab/jpdc-probe-certification/blob/cd24c9c99b916fedbceb9f14367b6585c0e1186b/jss/supplement/releases/PLAN.md). The implementation choices below specify details left open in the design. There were no omitted layouts or seeds.

## Result map

* evaluate.py and release.cpp draw indexed inputs for each endpoint with PCG64 seeds 62026000–62026255, then routing labels for each block. Read trace_24.npz, trace_48.npz and trace_96.npz for allowances in batches of 16. The array trace indexes block, configuration, method and field. Fields are billed calls, approval indicator, and actual calls to A, B, C. Identical outcome arrays share policy computations. The names array gives the exact order. locked indexes configuration, A count and B count with C filling the remainder. It counts approvals over 256 blocks, with infeasible triples left zero. hindsight records whether any triple succeeded for each path.
* The adaptive selector chooses the largest retained upper endpoint until all local checks pass. It then maximises weight times the positive difference between that bound and the empirical rate, divided by completed batches. Ties favour the lowest index. The marginal comparator first reserves all local minima. Labels are known in advance for routed schedules. Future outcomes remain hidden. Simultaneous testing divides error equally between the pooled test and the collection of local tests. Decision-only testing uses the intersection–union argument and has no simultaneous reporting guarantee.
* summarise.py computes risk.csv, summary.csv, differences.csv, layouts.csv and time_summary.csv. The main summary totals count all 32 configurations. Divide them by four to recover counts on eight distinct layouts. Differences use blocks as the paired unit. The frontier compares methods with simultaneous local guarantees from the original nine methods only. Tail means use the highest ceiling of five percent of bills. Timings in controller.csv are seven shuffled CPU sweeps after warming the endpoint lookup table.
* spare.py checks the one-spare-batch result and the adaptive-order counterexample. prefix.py checks the restriction on the mandatory routed prefix. See the corresponding TeX sources for proofs.
* [CONFIRM.md](CONFIRM.md) was [recorded](https://github.com/koffka-lab/jpdc-probe-certification/blob/a664e80f60d1743bead09bf10d07409ad046223c/jss/supplement/releases/CONFIRM.md) after the first comparison. confirm.py and confirm.cpp check the original 256 draws before using 100,000 fresh binomial histories per layout. See confirmation.csv and confirmation.npz. The latter holds all full-budget count triples and the paired array indexed by layout, triple and field (fixed approvals, both, adaptive alone, fixed alone). One-sided exact binomial bounds cover all discordance probabilities together by a union bound. They describe simulation uncertainty.
* [SWITCH.md](SWITCH.md) was [recorded](https://github.com/koffka-lab/jpdc-probe-certification/blob/a49adbc075e80b9e54e7248cedbb9a6e1b92ba96/jss/supplement/releases/SWITCH.md) after inspecting the simultaneous direct comparator. switch.py and switch.cpp update local bounds at each individual call and inspect the pooled bound every 16 calls. A targeted sample never enters the pool. A started batch is charged in full. switch_*.npz uses the same five fields on axes (256, 8, 3, 5). The three policies are continued direct, unscreened switch and screened switch. switch_audit.py verifies all 92,160 fields independently, including stopping bills on failed investigations.
* switch_summary.csv, switch_contrasts.csv, switch_layouts.csv and switch_controller.csv preserve the full grid. extra.py writes paths.csv, switch_time.csv and the figure. A selected query receives its previously measured duration each time its index recurs. Time totals and billed test slots use different units. CPU times and controller sweeps are hardware dependent.
* case_mix.py is a post hoc price and population sensitivity analysis. case_mix.csv includes the break-even fraction of ineligible candidates assuming equal weights within each class. Percentile limits use 10,000 resamples of 256 paired blocks with PCG64 seed 5636261. They exclude uncertainty about which layouts would occur in a real deployment. The matched comparison is exploratory and preserves direct approvals only for the same routing and evidence rules.
