# Dual-path certification acquisition with routine evidence and charged renewal

This study tests the unchanged joint completion rule against guarded threshold stopping (`guard256`) and an equally protected pure priced-marginal rule. It establishes a conditional **optional-audit resource advantage**, not universal lifecycle savings or a field reliability guarantee.

## Frozen design and complete outcomes

The [acquisition freeze](https://github.com/koffka-lab/jpdc-probe-certification/commit/f5100182916c632bfce982c15b11c9373d5528d1) precedes 40 fresh blocks, two configuration epochs, two allowances and three methods: **480 workflows**. The [target-usefulness freeze](https://github.com/koffka-lab/jpdc-probe-certification/commit/a4a4c0a768f24ff37370419340567c03c19e34a4) precedes 163,840 additional telemetry rounds. No block is dropped or replaced. Both protocols and exact frozen hashes are retained.

| Endpoint | Guarded | Priced marginal | Joint |
|---|---:|---:|---:|
| Routine evidence, constrained optional backup (MiB) | 2.4811 | 2.2985 | 1.7921 |
| Routine evidence, constrained new elapsed time (s) | 0.2297 | 0.1899 | 0.1409 |
| Renewal, constrained new backup including renewal (MiB) | 165.7130 | 165.5249 | 165.0111 |
| Routine evidence, larger-allowance optional backup (MiB) | 16.3177 | 16.3177 | 16.3177 |
| Renewal, larger-allowance optional backup (MiB) | 14.4036 | 14.4036 | 14.4036 |
| Larger-allowance replacements, routine / renewal | 40/40 / 40/40 | 40/40 / 40/40 | 40/40 / 40/40 |

Every constrained-allowance workflow returns the reactive fallback. With compatible routine evidence, joint completion reduces wasted backup payload by **27.77% against guarded** and **22.03% against marginal**. Eight-contrast-adjusted paired difference intervals are **[-0.793,-0.585] MiB** and **[-0.578,-0.435] MiB**. Corresponding new elapsed-time reductions are 38.69% and 25.82%. All controller work is measured; payload and wall time are distinct endpoints.

All **80 reference replacements** at the larger allowance are retained. Both simultaneous one-sided success lower bounds equal **0.91190**, exceeding the declared 0.90 requirement. All four prospective criteria pass. At this allowance, backup acquisition is identical and joint's processing makes optional acquisition **9.03%/6.89% slower** than guarded/marginal in routine conditions, and **8.35%/6.95% slower** after renewal. There is no uniform speed advantage.

## Operational interpretation and renewal boundary

The gateway already performs reactive telemetry work. Its 1000 baseline observations per context are physically executed and charged to the historical ledger. Compatible records can support optional qualification without paying again for the same completed work. This emulates routine evidence availability; it does not establish how often such evidence is valid in a field deployment.

The optional allowances are **6 MiB and 96 MiB of offered payload across both paths**. Renewal has a separate worst-case allowance of **250 MiB total payload**, including at most 218.75 MiB backup payload. The small optional allowance is not a total-job cap. Changed configuration and expiry require fresh evidence; its full acquisition and initialization are charged. Measured renewal averages 163.229 MiB of backup payload. Once charged, constrained new-backup savings fall to **0.42% and 0.31%**. Earlier routine-origin backup work, averaging 163.309 MiB, remains visible in the full ledger.

For a stipulated renewal fraction rho, the analysis mixes measured routine new cost and measured renewal-inclusive new cost. A 10% constrained backup saving persists up to fitted renewal fractions **2.70% against guarded** (descriptive bootstrap interval 2.30–3.11%) and **1.70% against marginal** (1.42–1.99%). These are accounting boundaries, not observed evidence lifetimes or field refresh rates. See `renewal_sensitivity.csv` for every specified fraction, including 25% and 100%.

## Useful replacements and complete short jobs

Independent streams execute both policies in every environment, irrespective of acquisition success. The target uses **34.58% less backup payload per round** in routine environments and **34.23% less** after renewal. Its aggregate receipt-failure fractions increase to 0.0906/0.0945 from reactive's 0.0241/0.0248. The fixed target trades resource use against the declared 0.15 controlled-law risk tolerance; this is not an accuracy or equivalence result.

Mapping every acquired outcome to its returned policy, including fallback, shows that **immediate reactive operation remains cheapest for the executed 1024-round jobs**. At the larger allowance, additional backup cost averages 9.103 MiB and 7.232 MiB. Conditional paired break-even estimates are about **2316 rounds [2024,2638]** and **2057 rounds [1865,2257]**. Required renewal is charged equally to both strategies and cancels from this paired difference. Repaying all new expenditure including renewal is a different quantity, separately reported in `deployment_analysis.json`. Crossings are ratios of means under continued law applicability, not observed long-job savings or individual guarantees.

## What the execution establishes

Two actual TCP relay processes, separate FIFO service queues and receiver processes execute 4-KiB frames. Receiver hashes and acknowledgement identifiers are verified. All offered backup copies are charged, including erased and redundant traffic. Primary and backup application service allocations are 125 and 32 MiB/s. The reactive continuation launches seven redundant frames before acknowledgement; the cheap continuation launches one. Every comparator has the same fixed policy pair, source access, risk protection, allocation and economic gate.

The paths share one host and kernel. **This is application-controlled dual-path execution, not kernel MPTCP or two physical WANs.** Controlled application erasures determine receipt outcomes; natural TCP loss, queue-induced failure, temporal drift and production reliability are not validated. Payload excludes headers and retransmissions, so no carrier-billing or energy claim is made. The seven-versus-one policy pair is not asserted to be an optimal routing design. Scarcity is an imposed optional communication allowance, not an observed commercial tariff.

## Integrity and post-freeze applicability wrapper

Reconstruction checks **45,446 acquisition transfer calls, 11,030 confidence states and 1,920 deployment transfer calls**. Acquisition executes 24.702 GiB of offered payload, with zero ledger discrepancy. All 40 stale caches are rejected. No observed confidence-bound miss occurred; that observation is not a new reliability guarantee.

The frozen reproducibility fingerprint contains generating-law parameters. The acquisition renewal decisions are also triggered by observable configuration change and expiry. A subsequently supplied `operational_cache.py` excludes unobservable generating parameters and replays **all 80 epoch decisions identically**. It deliberately cannot detect unannounced law drift. Its worst-case renewal-budget guard returns `defer` when the full prefix cannot be funded; exact-expiry, mismatch, unchanged decisions and insufficient-budget paths are checked in `check_cache.py`. This wrapper is a transparent post-freeze implementation correction, not another independent experiment. Frozen acquisition code and records remain unchanged.

## Reproduction

Keep `dualpath_revision` beside the repository's `optimized_completion` directory. Python with NumPy, SciPy, pandas and matplotlib is required; the controller dependencies and mathematical checks are in `optimized_completion`. Extract `Dual_Path_Records.zip` into `dualpath_revision` to create `records/` and `deployments/`. Verify `ARTIFACT_SHA256SUMS.txt` before analysis.

From the repository root, reconstruct without acquiring new traffic:

```sh
python dualpath_revision/analyze.py
python dualpath_revision/analyze_deployment.py
python dualpath_revision/check_cache.py
python dualpath_revision/plot_renewal.py
```

`analysis.json`, `deployment_analysis.json` and `cache_validation.json` report the checks and outcomes. Complete per-workflow tables, paired contrasts, short-job costs and renewal sensitivity are included. Analysis is deterministic from the archived measurements; machine-dependent elapsed times are retained rather than regenerated.

To repeat execution, use a separate checkout with empty `records/` and `deployments/`, retaining every frozen source and manifest. Run `python dualpath_revision/study.py`, then `python dualpath_revision/deployment.py` **sequentially** to avoid interference, then the four analysis commands. Both runners refuse to overwrite a completed block. A smoke test is available through `python dualpath_revision/study.py --smoke`. Running the study transfers tens of GiB through local TCP sockets. No privileged networking or remote connection is required. Do not select seeds or rerun individual failures to obtain a preferred result.

The full public supplement is https://github.com/koffka-lab/jpdc-probe-certification . Prior unsuccessful studies remain archived. The submission package contains the manuscript and editorial files only; its data-availability statement links this repository.
