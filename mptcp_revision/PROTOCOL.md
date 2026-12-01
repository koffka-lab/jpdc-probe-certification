# Frozen kernel MPTCP multi-path transport validation

The unchanged certification paper gains a supporting transport capability test.
This experiment does **not** rerun acquisition or establish that the certificate
law transfers to MPTCP. No new acquisition, billing or deployment-reliability
superiority claim will be inferred from it.

Eight independent execution blocks cross 1, 2, 4 and 8 paths, ordinary TCP and
kernel MPTCP, and three conditions: 8 Mbit/s per link, fixed 8 Mbit/s aggregate
capacity divided equally across links, and primary-link failure with 8 Mbit/s per
link. There are 192 transfers. Path-count order and the six within-count conditions
are randomized with seed 9310000 + block. All transfers, including failed TCP,
single-path failures and adverse performance, remain recorded. These are repeated
controlled executions, not independent field environments. No seed is selected or
repeated according to outcome.

Every transfer sends 1 MiB in two equal phases and verifies receiver SHA-256 ACKs.
Both directions have 5 ms per-link netem delay. Each path is a separate veth pair
between a client and a server network namespace. Server addresses are advertised
using the kernel path manager. Routing keeps the subflows on distinct interfaces.
The guest is Debian Linux 6.12.117+deb13-amd64, QEMU 10.0.13 TCG, two virtual CPUs
and 768 MiB RAM. The guest's management NIC is not an experimental path. Virtual
links share the guest and host CPU: no physical path independence is claimed.

MPTCP must negotiate without TCP fallback and expose exactly the requested number
of subflows with distinct client/server address pairs before payload measurement.
All interface counters are recorded before, between and after payload phases.
Socket establishment time is reported separately and included in an additional
setup-plus-transfer endpoint. TCP uses the first link, with the same per-link
configuration and the same complete payload; it has no multi-path scheduler.
The fixed-aggregate condition charges this limitation explicitly and is not an
equal-capacity single-link TCP comparator. The 1-path TCP cell supplies the 8-Mbit/s
single-link reference. Additional links imply additional configured capacity only
in the per-link condition.

In the failure condition, the client's first interface is disabled after the
first phase has been acknowledged; the same connection must deliver the second
phase over surviving paths. A five-second second-phase socket timeout applies to
both transports. Other transfers have a twenty-second socket timeout. Timed-out
or incomplete transfers are failures, not successful transfers with artificial
finite throughput. Interface bytes include protocol traffic and possible
retransmissions; they are virtual-interface counters, not carrier invoices.

Primary checks are exact subflow count, absence of fallback, complete digest-checked
delivery, nontrivial data on every established path, and survival after first-link
failure when N >= 2. All failures are reported rather than filtered. Secondary
results are paired transfer/setup-inclusive times and per-interface resource use.
Paired 95% Student intervals for the eight nonfailure protocol contrasts use a
Bonferroni adjustment; descriptive failure latencies and throughput are separate.
With eight repeats, success proportions are descriptive, not evidence of a high
production reliability requirement. VM timing is not hardware throughput.

Implementation development included four-/eight-path smoke transfers, retained
separately. An initial client-only endpoint configuration did not form all
subflows; replacing it with server address advertisement resolved the problem.
Those unsuccessful smoke outcomes remain public and are not confirmation data.
The study code and protocol are frozen before any of the 192 primary transfers.
