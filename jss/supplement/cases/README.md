# CPU service measurements

These fixtures run a lossless telemetry encoder and an approximate ranked query on synthetic requests. Each request runs all three candidate configurations and an incumbent implementation. The failure labels come from the returned bytes and query results. The generator supplies no failure labels. The experiment measures software in a single local process and makes no inference about traffic at a deployed site.

## Reproduce

Use CPython 3.12 with the standard library. The recorded environment used CPython 3.12.16, zlib 1.4 and SQLite 3.55.0 on Linux x86-64. Version details, hashes and the fixed seed are in `run.json`. From this directory run the following commands.

```sh
python3 verify.py
python3 verify.py --replay
```

The candidate log is stored losslessly as observations.csv.gz. Both verification and analysis restore the CSV locally after validating its hash.

The first command verifies the stored hashes, row counts, scores and failure flags. Every 64th request in each context also undergoes a separate check. For these 128 queries, direct sorting in Python recomputes the ranking and shortlist sizes without database queries or range pruning. For 128 compression requests the streaming interface of the same zlib library recomputes the output lengths and the round trip. The second command additionally executes every service again in a temporary directory and verifies a digest over all fields except timing. Compression lengths can depend on the version of zlib. For a separate retained measurement run, use `python3 measure.py --output new_run` with an unused folder.

`PROTOCOL.md` records the local design choices. `PLAN.sha256` identifies the measurement script and plan. The hashes document file identity and do not independently establish a preregistration date.

## Request generation and scoring

**Compression.** Each input contains a random number of synthetic telemetry records encoded as compact JSON. For contexts 0 and 1 this number is uniform on the inclusive integer ranges 32–160 and 48–192, respectively. A random starting timestamp is incremented once per record. The records include gateway and sensor indices, a 48-bit request identifier, power, latency, queue length and status. Actions 0, 1 and 2 use zlib levels 9, 4 and 1. Each must reproduce the exact input and occupy at most 4,096 bytes in one application frame. An oversized output counts as failure even when it decodes perfectly. Action 3 splits the raw input into as many 4,096-byte frames as necessary and reassembles it locally. The median raw input required four frames in each context. This fallback preserves the payload under a different framing allowance. It cannot serve as a successful single-frame competitor. The measurement omits transport, headers, network latency and retransmission.

**Retrieval.** A single fixed in-memory SQLite database contains 4,096 synthetic pickup offers. Locations are independent uniform integer coordinates in a 10,000 by 10,000 grid. Wait times are uniform integers from 0 to 800 seconds. Queries draw a fresh grid location uniformly with replacement. A lower score is better. For offer coordinates `(u,v)`, query `(x,y)` and wait `t`, the score is `(u-x)^2 + (v-y)^2 + (w*t)^2`, where `w` is 2 or 3 distance units per second in contexts 0 and 1. Ties favor smaller offer identifiers. This synthetic utility model represents different preferences for waiting.

Actions 0, 1 and 2 rank only the 72, 56 and 40 closest offers by planar distance, respectively, using the combined score to return ten. An index on the first coordinate supports an initial square of half-width 1,000. If the square has too few offers or the last selected offer lies farther than 1,000 units from the query, the implementation repeats the planar search over the full catalog. Every offer outside the square lies more than 1,000 units away, which ensures the shortcut preserves the planar shortlist. Action 3 uses a full SQL ranking by the combined score. A candidate must return ten distinct valid identifiers and match at least nine of the ten full-scan identifiers, equivalent to recall at ten of at least 0.90. Rank order within the ten does not affect this score. The full scan defines the reference, so its own perfect recall is by construction.

## Files and use in sequential comparisons

`observations.csv` contains 49,152 candidate runs. `fallback.csv` contains 16,384 reference runs. Together they cover 16,384 independent request draws across two services and two contexts, with four paired executions per request. The design conditions on the fixed retrieval database. Request content, random action execution order, database construction and the eight warm-up draws per context use distinct deterministic pseudo-random streams.

| Column | Meaning |
|---|---|
| service | compression or retrieval |
| context | 0 or 1 within a service |
| replicate | Request identifier 0 through 4,095 within a service and context |
| action | 0, 1 or 2 for the candidates and 3 for the reference |
| failure | 1 for failure of the applicable contract and 0 otherwise |
| elapsed_ns | Monotonic elapsed nanoseconds for one local invocation |
| value | Transmitted payload size in bytes for compression, including the raw payload for the fallback, or number of reference hits out of ten for retrieval |
| valid | Exact decoded payload or structurally valid query result |
| input_size | Uncompressed JSON byte count or number of database rows |

All four actions share each request. Use distinct request identifiers across successive observations in a context if the analysis assumes independent inputs. The same requests may be paired across competing controllers. Multiple policies, budgets, thresholds and configurations on these rows do not create further independent samples. A controller that claims sequential operation should see only the prefix and outcomes of selected actions. Aggregate rates below describe all measured inputs and must remain unavailable to the controller.

The measurement process pins to the highest available logical CPU where supported. Elapsed time includes the encoder and round-trip check or the query and ranking. It excludes data generation, table construction, warm-up, output logging and the retrieval comparison with the reference. A cost ledger for retrieval qualification should include a reference call when an exact result must be newly computed. If an oracle result is cached, account for its creation once. The timings include operating-system scheduling noise. They describe this implementation and environment. No deadline or threshold was tuned from them.

## Observations

Each row below represents 4,096 requests. The three counts follow the action order 0, 1, 2. The last column weights their observed fractions by 0.5, 0.3 and 0.2. These are descriptive estimates. A finite observed frequency of zero does not establish zero risk.

| Service | Context | Failures by candidate | Weighted observed failure |
|---|---:|---|---:|
| Compression | 0 | 0, 536, 1192 | 9.7461% |
| Compression | 1 | 781, 1394, 1982 | 29.4214% |
| Retrieval | 0 | 0, 28, 483 | 2.5635% |
| Retrieval | 1 | 26, 301, 1891 | 11.7554% |

Every run produced a structurally valid result. The reference paths recorded no failures under their respective contracts. Median elapsed times in microseconds were as follows.

| Service | Context | Action 0 | Action 1 | Action 2 | Reference |
|---|---:|---:|---:|---:|---:|
| Compression | 0 | 354.3 | 190.3 | 158.7 | 4.6 |
| Compression | 1 | 468.1 | 219.0 | 180.3 | 4.8 |
| Retrieval | 0 | 244.5 | 230.9 | 219.9 | 643.8 |
| Retrieval | 1 | 245.2 | 232.8 | 221.4 | 648.3 |

A raw multi-frame copy is inexpensive on this CPU and consumes more payload space. A shorter query shortlist often reduces computation and can miss more reference items. These cases test the economics of qualifying fixed alternatives, without establishing superiority of either replacement under a deployed workload.
