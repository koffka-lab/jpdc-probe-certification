# Real kernel MPTCP: multi-path implementation and measured results

The implementation establishes genuine Linux MPTCP connections over **1, 2, 4 and 8 distinct virtual links**, verifies negotiated subflows and receiver SHA-256 acknowledgements, and tests continuation after primary-interface failure. It uses an isolated MPTCP-enabled Linux guest because the host kernel does not support MPTCP.

The public freeze is https://github.com/koffka-lab/jpdc-probe-certification/commit/4d1be66fe7ec09f51b8a37bbb98c074f806952d7 . All **192 transfers in eight execution blocks** are retained. They compare TCP and MPTCP under per-link capacity, fixed total capacity and first-link failure.

| Paths | TCP per-link transfer (s) | MPTCP per-link transfer (s) | MPTCP normal success (of 16) | MPTCP primary-failure survival (of 8) | TCP primary-failure survival (of 8) |
|---:|---:|---:|---:|---:|---:|
| 1 | 1.163 | 1.192 | 16/16 | 0/8 | 0/8 |
| 2 | 1.161 | 0.669 | 16/16 | 8/8 | 0/8 |
| 4 | 1.206 | 0.480 | 16/16 | 8/8 | 0/8 |
| 8 | 1.172 | 0.448 | 15/16 | 7/8 | 0/8 |

There were **2 incomplete MPTCP negotiations** under the four-second subflow-establishment limit. Such runs are rejected, not relabelled as full-path successes or silently downgraded to TCP. The raw record includes the actual subflow addresses and the failure reason. These outcomes remain in the success denominators; complete-pair timing intervals are not reported when a cell has an incomplete matched population.

The four- and eight-path development smoke checks delivered actual payload on every subflow and survived disabling the first link. The primary study separately records each path’s byte and packet counters. These counters include virtual-interface protocol overhead and possible retransmission, but are not physical carrier billing measurements.

## Capacity and timing interpretation

In the per-link condition every link has 8 Mbit/s service and 5 ms one-way delay. More paths therefore add configured bandwidth. The fixed-total condition instead divides 8 Mbit/s across all links. TCP in that condition has access to only the first, narrower link; comparing it with MPTCP is a capability comparison, not equal-capacity single-link TCP. Compare against the one-path 8-Mbit/s TCP cell before attributing an advantage to path count alone.

| Paths | TCP fixed-total transfer (s) | MPTCP fixed-total transfer (s, completed runs) | MPTCP completions |
|---:|---:|---:|---:|
| 1 | 1.176 | 1.201 | 8/8 |
| 2 | 2.316 | 1.350 | 8/8 |
| 4 | 4.509 | 1.705 | 8/8 |
| 8 | 8.854 | 2.509 | 7/8 |

`contrasts.csv` reports paired differences and Bonferroni-adjusted 95% intervals for eight nonfailure contrasts per endpoint. Connection-setup-inclusive times are separate from payload-transfer times. Guest startup and topology construction are not included in that endpoint; full request elapsed times are retained separately in the raw records. Failed transfers have no fabricated throughput. The first-link failure is injected only after the first half-payload is acknowledged; successful completion requires the same connection to deliver the remaining half through surviving links.

Reconstruction checks all 192 transfers. The data-integrity result is **PASS**; the all-protocol-checks result is **False**, reflecting retained outcomes rather than a claim that every attempted connection succeeded. 2 attempts stopped before the pre-payload counter snapshot, so their per-transfer byte window is missing, not zero. Their elapsed failure time and negotiation outcome are retained. This prevents treating these records as a complete acquisition-cost ledger.

## What this adds to the paper

The testbed now supports actual MPTCP and more than two paths, with independently shaped links, measured interface traffic and enforced subflow verification. The result supports protocol implementation and controlled failover capability. **The certification acquisition controls have not been rerun over these MPTCP outcome laws**, so this experiment does not establish additional acquisition savings, replacement-risk protection or transfer of the earlier certificate. Switching transport changes receipt, retransmission and resource distributions and requires compatible new evidence.

MPTCP itself is established technology; it is not presented as the novel algorithm. The paper’s structural completion method and the earlier guarded/marginal acquisition comparisons remain separate. This transport study should not receive credit for their savings.

## Limits and reproduction

All paths are separate veth links between two namespaces within a Debian 6.12.117 guest. They share guest/host compute. QEMU 10.0.13 uses TCG software emulation, two virtual CPUs and 768 MiB RAM. The management NIC is separate. This is genuine kernel protocol execution over virtual paths, **not multiple physical WANs or a multi-host deployment**. Virtual-machine timing is not a native hardware benchmark. Eight repetitions do not establish production reliability or high-probability replacement success.

Source, frozen protocol, runtime package hashes, all records, counters and analysis are public at https://github.com/koffka-lab/jpdc-probe-certification/tree/main/mptcp_revision . Follow `README.md` to build the isolated guest and repeat the smoke check, complete study or deterministic record analysis. The runtime requires no privileged host networking; third-party binaries are downloaded separately and not redistributed in the supplement.
