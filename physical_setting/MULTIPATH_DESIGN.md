# Multipath extension: proposed, not executed

The completed single-host TCP study does not implement multipath routing or MPTCP.
Eight sender connections are not eight alternative routes. Changing Reno/BBR on
loopback would not establish path diversity either.

The strongest operational extension is a dual-homed telemetry or federated gateway
with a normal fixed-access path and a metered cellular backup. The deployed reactive
policy invokes backup when receipt history indicates missing strata. A proposed
replacement changes that continuation, for example by restricting backup use or
using selective redundant transmission. The acquisition controller decides whether
there is enough budget and evidence to qualify that replacement. It does not invent
a new multipath transport protocol.

Linux MPTCP separates a path manager from a packet scheduler and supports using
multiple interfaces and failover. It may fall back to plain TCP, so successful
socket creation alone is not evidence that two subflows were used. Reference:
https://docs.kernel.org/networking/mptcp.html and RFC 8684:
https://www.rfc-editor.org/rfc/rfc8684.html .

Keep the acquisition comparison separate from routing quality. Joint completion,
guarded threshold and priced marginal must each have identical routing actions,
target policy, historical data, risk requirement, fallback and source access. Also
compare immediate use of the already qualified reactive policy. Default MPTCP is a
transport baseline, not an equally protected certification-acquisition comparator.

Use two genuinely distinct interfaces/links, or an explicitly emulated topology
with two separately controlled queues. Include a shared-bottleneck condition and
correlated failures; never calculate joint reliability as the product of independent
path probabilities without evidence. Freeze path asymmetry, payload sizes, offered
load, queue limits, deadlines and audit allowances before fresh runs. Include idle
and contended regimes and both feasible and budget-constrained targets.

Record application bytes, per-interface bytes, retransmission/reinjection, duplicate
payloads, cancellation and drain time, queue occupancy, controller CPU, wall time,
actual path use and replacement success. Charge all paths and failed acquisitions.
Do not equate a payload-byte counter with wire bytes, cellular billing or energy.

The audit state/fingerprint must identify interfaces, routing policy, scheduler,
payload/deadline specification and workload regime. Alterations that change the
conditional receipt law require fresh relevant evidence or a justified transfer
bound. Natural path failures can depend on queue history, so a stable injected fault
law does not validate stationarity in deployment. Baseline evidence may be retained
only for unchanged compatible actions and laws; new candidate actions still need
their own protected evidence. Reuse earlier candidate-action data whenever valid,
so the advantage is not manufactured by forcing avoidable repeat audits.

Claim to test: under a prespecified maintenance traffic allowance, joint completion
reduces paid backup-path acquisition and/or occupied audit time against both controls
without losing the reference replacements. It need not outperform the transport
algorithm itself or improve complete-job cost in every operating regime.

Current evidence: the single-path pilot measures optional acquisition traffic and
time under controlled faults. No result from it is labelled a multipath result.
