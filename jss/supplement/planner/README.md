# Unforced SQLite planning across four builds

This secondary diagnostic addresses whether a database build can change work on a service even if the application schema stays fixed. It reuses the four builds, taxi rows and calendar split in [the release study](../releases/). The SQL workload is distinct. It is a controlled comparison on the same host and does not constitute another independent deployment. The [local plan](PLAN.md) and SHA-256 record were prepared before collecting these query results.

## Repeat the checks

Run the following in this directory with Python 3.12 and NumPy. The archived audit reads the companion study's numeric input table and imports its standard-library SQLite C binding. It requires no external libraries beyond NumPy and uses no network calls.

```sh
python3 planner.py
```

To re-execute the SQL as well, pass the same four local library files in the same order as in the companion study and an unused output directory. The libraries are external dependencies. The script checks their versions, compile options, source IDs and exact SHA-256 identifiers against [builds.json](../releases/builds.json) before running. Different build options can change work at the same SQLite version.

```sh
python3 planner.py --libraries "$SQLITE_336" "$SQLITE_346" "$SQLITE_347" "$SQLITE_351" --out /tmp/fresh-planner-check
```

The program reruns all queries, compares every answer with independent Python computations and checks all raw arrays, plan text and summary values against this directory. The initial collection and a second execution matched. No machine timings enter the tables.

## Data and interpretation

* **runs.npz** holds integer arrays. The two index lists are zero-based source row numbers of retained pickups, with 699 calibration and 849 evaluation times. The training array `train` has dimensions (3, 699, 2). The evaluation array `test` has dimensions (4, 3, 849, 2). Its first axis indexes builds 3.36.0, 3.46.1, 3.47.2 and 3.51.2. Both arrays index distinct fares, matching pairs, and sums of top fares in that order. The final axis gives VM steps and the returned integer. All 6,433 source rows are retained for answering the queries. Every fourth qualifying pickup is selected after stable sorting by time separately in each period.
* **plans.json** captures the query-plan node, parent and detail at the first evaluated binding. A change of display text alone would be insufficient evidence of different work. Only the DISTINCT query switched from a temporary tree to a covering index. This matches the documented option added in [SQLite 3.46.0, item 5.2](https://sqlite.org/releaselog/3_46_0.html).
* **summary.csv** reports mean VM operations and observed failures across the same 849 evaluation timestamps. The reference limits of 32,454, 52,727 and 11,205 operations come from the nearest-rank 95th percentiles of each query on 3.36.0 during calibration. An incorrect answer or a strictly higher count is a failure. No wrong answers occurred. The weighted row combines endpoint means and fractions with shares 0.60, 0.30 and 0.10. The final columns report whether the observed weighted fraction was at most 0.15 and whether this and all local 0.25 ceilings held. These are descriptive checks on the retained finite set, without a sequential approval test or a claim about future traffic.
* **results.tex** contains the manuscript paragraph. It requires the main article's hyperref package.

For 3.36.0, 3.46.1, and 3.47.2, the three endpoints had 0, 8 and 0 failures. For 3.51.2 the counts were 0, 8 and 2. Every ranking query on the last build used a different number of operations from 3.36.0. Mean ranking work rose even though mean weighted work fell. The counters measure [virtual-machine instructions](https://sqlite.org/c3ref/c_stmtstatus_counter.html). They should not be read as CPU cycles or wall time. No build fell outside the study limits.
