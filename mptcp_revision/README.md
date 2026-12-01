# Kernel MPTCP over one, two, four and eight virtual paths

This implementation uses actual Linux MPTCP sockets (`IPPROTO_MPTCP=262`), a
kernel path manager and separate veth links. It is not application-level striping
over unrelated TCP sockets. The host does not support MPTCP; an isolated QEMU
guest supplies a kernel compiled with `CONFIG_MPTCP=y`. No host network settings
are changed and no privileged host connection is needed.

## Topology and verification

Client and server run in different network namespaces in the guest. For N paths,
N separate veth pairs connect them using addresses `10.77.i.1` and `10.77.i.2`.
The server advertises additional addresses through `ip mptcp endpoint ... signal`.
Each experimental interface has its own netem service rate and delay. The
management connection uses a separate guest NIC and carries only commands/results.

Before measuring payload, the client reads `MPTCP_INFO` and
`MPTCP_SUBFLOW_ADDRS`. It requires no TCP fallback, exactly N subflows and distinct
local/remote addresses. Kernel MPTCP byte/retransmission counters are retained
alongside interface counters. Every payload phase is acknowledged with a receiver
SHA-256 digest. Interface counters are recorded before, between and after payload
phases. In failure tests, the first client interface is disabled between phases
while the same MPTCP connection remains open.

The four- and eight-path smoke tests establish all requested subflows, carry
payload on every path and complete after primary-interface failure. Complete
smoke results and the unsuccessful initial endpoint-configuration diagnostic are
retained. These are development checks, separate from the frozen primary study.

## Scientific scope

These are **real kernel MPTCP subflows over controlled virtual links**. They share
one guest kernel and one host computer. They are not independent WANs, carrier
links, physical routers or a multi-host hardware deployment. QEMU uses software
CPU emulation (TCG); measured wall times are virtual-testbed results and must not
be presented as native hardware throughput.

The primary protocol crosses 1, 2, 4 and 8 paths, TCP/MPTCP and three conditions
over eight execution blocks. All 192 transfers are retained, including timeouts
and incomplete negotiation. The fixed-total-bandwidth condition divides an
8-Mbit/s aggregate allowance among the interfaces. TCP in that cell uses only
the first, correspondingly narrower interface. The 1-path TCP result supplies
the separate full-8-Mbit/s single-link reference; the protocol does not disguise
these as equal-capacity TCP comparisons.

This transport validation does **not** re-estimate certification risks, run the
acquisition controls over MPTCP, demonstrate additional acquisition savings, or
justify reuse of a certificate from the earlier application-erasure experiment.
Changing to MPTCP changes receipt/recovery and resource laws, so new compatible
evidence is required. Multipath transport is established technology; the paper's
proposed contribution remains certificate acquisition and stopping.

See `RESULTS.md`, `analysis.json`, `summary.csv`, `contrasts.csv` and
`path_counters.csv` for the complete measured outcomes. `PROTOCOL.md` and
`FREEZE.json` identify the prospective design and frozen sources.

## Run and reproduce

On a Debian 13 x86-64 host, prerequisites are Python 3.13 with its system standard
library, `apt-get`, `dpkg-deb`, `ldd`, `ip`, `tc`, and `ss`. Analysis additionally
uses NumPy, pandas and SciPy. Runtime preparation downloads approximately 160 MB
of Debian packages into a local directory, extracts them without installation,
and requires roughly 0.5 GB of temporary disk space. The exact measured kernel,
QEMU version and package hashes are in `runtime_manifest.json`;
`guest_file_hashes.json` also records guest files copied from host Python and libraries. Current repository
packages can change; compare that manifest before claiming an exact platform
reproduction. This archive does not redistribute third-party runtime binaries.

```sh
python mptcp_revision/prepare_runtime.py
python mptcp_revision/build_guest.py
python mptcp_revision/start_guest.py smoke.py
```

`start_guest.py` launches the guest and the chosen host-side runner in the same
process/network environment, then terminates the guest. The loopback management
port is 19090. Do not run two instances concurrently. QEMU needs neither KVM nor
host network administration; it uses TCG and a user-mode management interface.

To reproduce analysis of the existing records:

```sh
python mptcp_revision/analyze.py
```

To acquire another complete study, use a separate checkout with an empty
`mptcp_revision/records` directory, retain the frozen source and manifest, then:

```sh
python mptcp_revision/start_guest.py study.py
python mptcp_revision/analyze.py
```

The runner refuses to overwrite acquired blocks. Retain failed transfers and
use a newly declared population for changes to the configuration or stopping
limits. Do not mix smoke checks, changed implementations or selective retries
into the frozen population.

## Primary implementation references

- Linux kernel MPTCP documentation: https://docs.kernel.org/networking/mptcp.html
- Kernel MPTCP settings: https://docs.kernel.org/networking/mptcp-sysctl.html
- MPTCP protocol: https://www.rfc-editor.org/rfc/rfc8684.html

The Debian 6.12 guest uses `net.mptcp.pm_type`; later kernels also expose the named
`net.mptcp.path_manager` interface. The implementation leaves the built-in kernel
path manager selected and configures endpoints and limits explicitly.
