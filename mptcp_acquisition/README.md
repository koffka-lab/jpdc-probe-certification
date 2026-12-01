# Live MPTCP certification acquisition

This extension reruns the existing **pure joint completion**, **guard256**, and
**pure priced-marginal** controls on kernel MPTCP ACK-deadline outcomes. It includes
an immediate-reactive control and subsequent complete jobs. It is distinct from
the earlier `mptcp_revision` transport-capability/failover experiment and from the
application-erasure `dualpath_revision` study.

The confirmation sources and criteria were publicly frozen at
[`6c3bc36004c9534380600c70db1dce69d55bd328`](https://github.com/koffka-lab/jpdc-probe-certification/commit/6c3bc36004c9534380600c70db1dce69d55bd328)
before the first confirmation block. `PROTOCOL.md` is authoritative. `FREEZE.json`
identifies unchanged source bytes, including external controller dependencies.
Analysis and presentation scripts are written separately and are not part of the
pre-outcome algorithm freeze.

`EXECUTION_INTERRUPTION.md` documents the session boundary after block 020 and
the continuation of the remaining blocks. No completed or checkpointed workflow
is replaced. `session_summaries.csv` keeps this boundary visible. Possible
unrecorded preparation before the interruption is not assigned a fabricated zero
expense; the per-workflow comparisons are complete, but a full research-campaign
origin ledger cannot be reconstructed for that interruption window.

## Population and measurements

* 48 independently seeded workload blocks, each crossing four and eight paths.
* Three acquisition controls at two allowances, plus immediate reactive.
* 576 acquisition workflows and 96 immediate-reactive workflows.
* 200 standing reactive observations in each of two contexts per contract.
* 128 deployment records following each workflow, retaining fallback outcomes.
* Whole acquisition and complete-job elapsed time, controller elapsed time,
  per-path interface bytes, management payload, timely records, cancelled records,
  actual payload and all confidence/stopping updates.

This is real Linux MPTCP over independently shaped **virtual** links inside one
software-emulated guest. It is not a multi-host or independent-WAN benchmark.
There are no synthetic Bernoulli failure bits. Workload sizes are randomized;
receipt outcomes come from live ACK timing. ACK processing and cancellation are
part of the measured operation. A partial record is discarded, not counted as
useful delivery. A full record acknowledged after its deadline is a deadline
failure even if physically committed.

## Reconstruct the saved experiment

Use Python 3 with NumPy, SciPy and pandas. Records are in `records/`; if supplied
as `records_*.zip` bundles, extract without flattening their `records/` prefix.
Then run from repository root:

```sh
python mptcp_acquisition/analyze.py
python mptcp_acquisition/make_report.py
python mptcp_acquisition/lifetime_analysis.py
```

The analysis requires all 48 completed blocks, checks frozen hashes, reconstructs
each workload and observation ledger, repeats confidence updates and structural
stop bounds, and verifies recorded transport/counter invariants. `--partial`
performs integrity checks on completed blocks without producing a final verdict.

`analysis.json` reports every frozen criterion separately. `outcomes.csv` retains
every workflow. `contrasts.csv` contains both budget strata and all replacement
discordances. The context/size tables, per-path bytes and immediate-reactive
comparison prevent a resource saving from being interpreted as unconstrained
throughput superiority. `RESULTS.md` reports failures as well as improvements.

## Re-execute

Prepare the pinned Debian/QEMU runtime following `mptcp_revision/README.md`, using
its download manifest and `prepare_runtime.py` / `build_guest.py` instructions.
The original guest filesystem and frozen `mptcp_revision/guest_agent.py` are
dependencies. Third-party runtime binaries are downloaded separately; they are
not redistributed here. Then:

```sh
python mptcp_acquisition/build.py
python mptcp_acquisition/start.py study.py
```

The guest and host study must run in the same network namespace/process environment. A
separately executed command may not see the forwarded management port. The
runner cleans up its guest on exit. It does not need privileged host networking
or KVM. The study refuses to overwrite completed records; preserve the original
record directory before a separately identified replication. Never substitute a
replication for a failed primary block.

## Interpretation and provenance

The fixed 6000-record horizon is used by the nominal-deadline repayment gate.
Only 128 records per workflow are executed after acquisition. Neither the gate
nor its longer horizon establishes actual wall-time, byte or field-lifetime
repayment. Baseline admission, replacement success and service risk are distinct.
Physical confidence calculations retain the stated stable-law and independence
assumptions; configuration checks alone do not verify them.

The two cost ledgers treat the same measured standing evidence either as
compatible routine work already available or as newly purchased renewal. The
renewal ledger adds standing acquisition and topology setup to **all** methods.
These are accounting views of one population, not two experiments. The data
interface ledger includes both directions and protocol overhead. Management
message payload is recorded separately; its headers are not included there.
Guest boot is a one-time testbed preparation expense, outside per-contract jobs.

The development archive retains the initial latency study, target-mixture
pilots, the final-design pilot and the full-protocol smoke test. Those runs helped
choose deadlines and target mixture and are not confirmation evidence. Early
development used a different workload-index key and server ACK configuration;
the immutable confirmation source is the reproducible specification for the
reported primary experiment. All development records are retained without a
claim that the final source recreates each earlier implementation byte for byte.

## Complete public records

Download [MPTCP_Live_Acquisition_Records.zip](../supplement/MPTCP_Live_Acquisition_Records.zip). Extract into a working directory without flattening paths, then follow the reconstruction commands above. The archive includes all confirmation records, development outcomes and standalone source dependencies. Checksums and publication details are in [MPTCP_SUPPLEMENT.md](../MPTCP_SUPPLEMENT.md).
