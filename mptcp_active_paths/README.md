# Four-active-path MPTCP acquisition confirmation

This experiment applies the unchanged pure joint certificate-completion rule,
guarded threshold and pure priced-marginal control to live kernel MPTCP receipt
outcomes. It asks whether a constrained qualification request wastes less actual
time and secondary-link traffic while useful replacements remain available.
The protocol does not claim a new transport scheduler or unconditional benefit
over immediate reactive service.

The source, protocol and primary analysis were frozen publicly at
[06913001e0d79e47d25bfa786ba23d3d8a52af6c](https://github.com/koffka-lab/jpdc-probe-certification/commit/06913001e0d79e47d25bfa786ba23d3d8a52af6c).
`FREEZE.json` hashes every frozen source and external controller dependency.
`PROTOCOL.md` is authoritative. Later report, plotting, lifetime and corrected
size-diagnostic scripts are postprocessing, not changes to that freeze.

## Population and scope

- Forty fresh contracts, three controls at two allowances, and immediate reactive:
  280 jobs, each attempting 128 subsequent deployment records.
- Four separately shaped virtual paths inside one software-emulated guest,
  verified through socket metadata and actual interface traffic.
- A 32-chunk send window, receiver digest acknowledgements and acknowledged
  discard of incomplete records. No synthetic erasure labels.
- Same indexed workloads, returned target, baseline evidence, source access,
  variance allocation and statistical protection across acquisition controls.
- Actual acquisition time, total job time, secondary/all-interface traffic,
  controller processing, useful delivery, service failures and evidence renewal.

All failures remain in the population. The larger allowance is a reference for
replacement availability; the constrained allowance tests avoided waste. A
lower byte count caused by abandoning large records is a service tradeoff, not
equal-work throughput superiority. The 6000-record nominal repayment horizon
is not the executed job length or a guarantee of actual repayment.

## Reconstruct

With Python 3, NumPy, SciPy and pandas, run from the archive/repository root:

```sh
python mptcp_active_paths/analyze.py
python mptcp_active_paths/service_analysis.py
python mptcp_active_paths/lifetime_analysis.py
python mptcp_active_paths/operational_diagnostics.py
python mptcp_active_paths/make_report.py
```

The frozen analysis requires forty completed records. `--partial` checks
completed blocks without reporting a final experimental verdict. It reconstructs
raw ACK outcomes, indexed workloads, controller states, confidence intersections,
stopping bounds, expenditures and exact subflow addresses. It reuses frozen
mathematical functions rather than independently reimplementing their formulas.

The size labels in the frozen analysis were inherited from the paced study.
Use the two `*_corrected.csv` size files produced by `service_analysis.py`.
`ANALYSIS_CORRECTION.md` explains this diagnostic correction. Original outputs
remain archived; no primary criterion or outcome changes.

`analysis.json` gives all six prospective criteria separately. `outcomes.csv`
retains every job; `contrasts.csv` contains all paired comparisons and replacement
discordances. The exploratory lifetime analysis bootstraps paired blocks and
retains infinite ratios when future saving is nonpositive. `RESULTS.md` reports
supported advantages, failures and applicability boundaries together.

## Re-execute

Prepare the pinned Linux/QEMU runtime using `mptcp_revision/README.md` and its
runtime manifest. Third-party binaries are downloaded separately, not included
in this research archive. Then run:

```sh
python mptcp_active_paths/build.py
python mptcp_active_paths/start.py study.py
```

Keep host controller and guest in the same execution/network namespace. The
runner launches and cleans up the guest; it does not require privileged host
networking or KVM. It refuses to overwrite completed blocks. Preserve all primary
records before a separately labelled replication; do not replace an unsuccessful
contract. Do not run another physical guest or heavy rendering workload during
confirmation.

## Development and prior evidence

`DEVELOPMENT.md`, `pilot.json`, the control-pilot records and prior100-pilot records
preserve the design process. The eight-path pilot doubled payload and failed
baseline qualification; this cannot isolate a path-count effect. The forty-block
confirmation is explicitly four-path evidence and does not pool these pilots.

The earlier `mptcp_acquisition` paced-record study remains separate and complete.
It supports acquisition-time savings with matched replacements, but one
complete-job contrast is inconclusive and its payload mainly uses the primary
subflow. Neither study establishes independent physical WAN behavior or a field
reliability guarantee. Runtime dependence and unobserved drift keep physical
certificates nominal despite successful configuration and expiry checks.

The frozen output field `stale_records_rejected` counts detected epoch or
fingerprint mismatches with the preceding block's metadata. The runner collects
new standing evidence for each block; this counter is a bookkeeping diagnostic,
not a record of production-cache reuse attempts. Routine-evidence and renewal
costs are two accounting views of the same collected population.

## Complete public records

Download [MPTCP_Active_Path_Records.zip](../supplement/MPTCP_Active_Path_Records.zip). Extract into a working directory without flattening paths, then follow the reconstruction commands above. The archive includes all confirmation records, development outcomes and standalone source dependencies. Checksums and publication details are in [MPTCP_SUPPLEMENT.md](../MPTCP_SUPPLEMENT.md).
