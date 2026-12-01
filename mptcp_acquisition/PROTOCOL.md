# Frozen live MPTCP certification and complete-job comparison

## Objective and operational obligation

Test the unchanged joint certificate-completion screen against guarded threshold
(`guard256`) and pure priced-marginal stopping under **live kernel MPTCP receipt
outcomes**, not replayed Bernoulli labels. The service qualifies a shorter deadline
for variable-size telemetry records while retaining a reactive deadline. The
declared service constraint is marginal ACK-deadline risk at most 0.15 in each of
two workload contexts. It does not require the same risk for each record size.
Large-record losses and useful completed records will be reported explicitly.

The concrete policy is a mixture using the 24-ms continuation with probability
0.30 and the 64-ms reactive continuation otherwise. The initial history is absence
of a complete receipt by 8 ms. Nominal charged deadlines are `1 + J*(kappa-1)` units
with kappa 8 or 3 and a unit of 8 ms. Allocation and all three stopping rules share
the same confidence construction, candidate, source access and nominal repayment
gate. The only controller code changes are conversion of computation by the
declared unit and omission of generating-law oracle evaluation fields. The
continuation-error protection and risk-error allocations are unchanged.

The nominal gate has 6000 remaining records. It is **not a wall-time or wire-byte
guarantee**. Actual elapsed operation, interface bytes and valid received records
are measured separately. Certificate applicability to future MPTCP timing retains
the stable-law assumptions; physical bounds are nominal. Reset workloads and
acknowledged cleanup mitigate history effects but do not prove distributional
transfer or independence of kernel timing.

## Actual transport and cancellation

The MPTCP-enabled Debian 6.12.117 guest uses the existing isolated QEMU TCG testbed.
Four/eight distinct veth paths each receive 32 Mbit/s and 0.2 ms one-way delay.
Both contexts use persistent MPTCP connections. Exact subflow count and absence
of TCP fallback are verified. The kernel address-advertisement retry is one second;
connection establishment still has a eight-second limit. All startup failures are
retained and charged. Small paced telemetry may leave established paths idle;
per-interface data use is reported rather than equated with subflow count.

Records contain 1, 4 or 16 actual 4096-byte chunks. Each chunk is checked and
SHA-256-acknowledged by the receiver. The sender stops starting chunks at the
selected deadline, drains/acknowledges the current chunk, and sends an acknowledged
cancellation for incomplete records. A receiver commits only the final complete
record or acknowledges discard of a partial record. Every sent byte, overshoot,
late acknowledgement and cleanup remains charged. No synthetic erasure bit is
provided. A record fails when its final ACK is absent by its selected deadline.

## Independent confirmation population

Forty-eight new blocks, seeds `9460000 + 100*block + paths`, cross four and eight paths.
Each block randomly orders path counts and workflows. There are **96 environment
contracts, 576 acquisition workflows and 96 immediate-reactive controls**. For
each contract, the long-record probabilities are uniformly selected from
[0.18,0.22] and [0.23,0.27] in its two contexts; short-record probability is 0.15
and the rest are medium records. They are known to the workload generator, not
the acquisition decisions. Workload draws are indexed and independent by source;
comparators share the same workload prefixes but execute fresh network traffic.

Every contract physically acquires 200 reactive observations per context after
eight warm-up observations per context. This standing prefix is shared fairly by
the controls. Each workflow starts new verified connections and pays for the
same warm-up. The optional nominal allowances are **96 and 3072 units/context**.
The small allowance is 1.536 seconds of nominal acquisition over both contexts;
it is not a cap on uncontrolled elapsed time, initialization or cleanup.

Each workflow then executes **128 further telemetry records**, balanced across
contexts, using its returned target or reactive fallback. Workload and mixture
streams are independent of acquisition, matched by block across policies, and
all outcomes are retained. Immediate reactive executes its own fresh stream with
the same workloads and valid baseline evidence, initialization and warm-up. The
complete job is timed from connection initialization through final cleanup.
No measured job is replaced by extrapolated savings. The 6000-record nominal
horizon is not presented as an executed deployment lifetime.

## Accounting and renewal

Record whole acquisition and complete-job wall time, controller elapsed time,
per-interface bidirectional bytes, management-message payload, received records,
deadline failures and cancellation. Client-interface counters cover both data
and receiver ACK directions. Management payload is a separate metric because
its transport headers are not in the data-interface ledger. Acquisition and
deployment snapshots plus final cleanup allow complete-job partitioning.

Standing work remains in a full origin ledger. For an optional qualification
using compatible routine evidence, do not bill that completed work twice. Also
report the **fully charged renewal ledger** by adding the physically measured
standing acquisition and environment setup to every workflow, including immediate
reactive. These are two accounting perspectives on measured work, not two
independent populations. The path-count change rejects the previous configuration
fingerprint; epoch expiry also prohibits reusing evidence across blocks. These
checks do not detect undeclared workload drift. No unsuccessful admission,
negotiation, audit or cancellation is removed.

## Endpoints and frozen criteria

Primary: actual acquisition wall time, including connection initialization,
warm-up, management and controller processing, against each strong control in
the constrained allowance. Secondary: executed complete-job wall time and
interface bytes, renewal-inclusive costs, useful completed records and target
service/resource tradeoffs. Eight paired contrasts (two path counts, two budgets,
two controls) receive Bonferroni-adjusted 95% Student intervals per endpoint,
using blocks as replicates. Both budget strata and all failures remain visible.

Prospective operational success requires:

1. At least 10% lower constrained acquisition wall time against **each** control
   at both path counts, with all corresponding adjusted paired intervals below zero.
2. At least 5% lower constrained complete-job wall time against each control at
   both path counts, with corresponding adjusted paired intervals below zero.
3. All three methods satisfy the same larger-allowance replacement requirement:
   simultaneous one-sided exact success lower bounds exceeding 0.90 across their
   six path/method cells (error allocation 0.05/6). Joint has no smaller aggregate
   replacement count than either control in those cells. All individual discordances,
   including any constrained-budget replacement lost or gained, remain reported;
   fresh network executions are not assumed to have identical outcomes.
4. The admitted target's executed data show lower per-record transmission than
   reactive, while observed context risks and received-record counts are reported
   without inferring reliability from a non-significant difference.

The per-policy deployment comparison retains failed acquisitions as returned
fallbacks; any target-only diagnostic is clearly separated from full-workflow
comparisons. An unfavorable immediate-reactive result, unsuccessful large-budget
investigation or extra computation remains reported. A failure of any criterion
is a failure of the full prospective claim, not grounds for excluding settings.

## Development and reproducibility

The initial latency pilot, 0.40-mixture controller pilot, 0.30-mixture pilot and
final 24-ms/tight-budget pilot are development only and remain archived. They
motivated a conservative mixture and ACK_NODELAY configuration before confirmation.
A separate protocol smoke test checks framing, cancellation, measurements and
the full workflow; it is excluded from confirmation. No primary contract has
been observed before this freeze. If a correction is required, record it, retain
affected runs and distinguish any fresh confirmation population explicitly.
