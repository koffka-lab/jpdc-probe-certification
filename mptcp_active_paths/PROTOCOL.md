# Frozen confirmation with four active MPTCP data paths

## Question and scope

Does the unchanged pure joint certificate-completion rule reduce the measured
burden of optional deadline qualification against equally protected guarded
threshold and pure priced-marginal acquisition when several MPTCP subflows carry
payload? The application has compatible routine reactive evidence, a constrained
qualification allowance and a more generous reference allowance. No claim of
universal superiority to immediate reactive operation is made.

This follows, and does not replace, the complete 48-block paced-record study.
That study supports acquisition-time savings and matched replacements but fails
one complete-job contrast and sends almost all payload on the primary subflow.
Its results remain visible. The present pipeline, payloads and shorter historical
prefix were developed separately; their pilots are not confirmation evidence.
The eight-path development case doubled payload and failed baseline qualification;
it is retained and cannot isolate an effect of path count alone. The present
confirmation is explicitly limited to **four active paths**.

## Transport and service requirement

Use the pinned Linux 6.12.117 MPTCP guest under QEMU TCG, two virtual CPUs and
768 MiB RAM. Client/server namespaces have four distinct veth links, each with
32 Mbit/s service and 0.2 ms one-way delay. Require four distinct subflow address
pairs and no TCP fallback. These are virtual links on one host, not independent
physical WANs. The default kernel scheduler chooses subflows; the controller does
not implement a new MPTCP scheduler or routing algorithm.

Each context has a persistent connection. The sender permits at most 32 outstanding
4096-byte chunks and uses a concurrent ACK reader. The receiver checks frame
sequence and returns a SHA-256 ACK for every chunk. A record is committed only
when its last chunk arrives. At the selected deadline the sender stops starting
chunks, drains and charges outstanding data, and obtains a discard ACK for an
incomplete record. No failure labels or packet-erasure bits are synthesized.

Record sizes are 4, 32 or 256 chunks (16 KiB, 128 KiB or 1 MiB). Initial history
is missing complete receipt at 16 ms. Reactive and cheaper continuation deadlines
are 256 and 64 ms, respectively, corresponding to tariffs 16 and 4. The target
uses the cheaper continuation with probability 0.30, independently of size. The
service obligation is marginal deadline risk at most 0.15 in each context, not
the same bound for each size subgroup. Report large-record failures and useful
delivery, not just reduced traffic.

## Frozen population and acquisition controls

Forty new blocks use seeds `14946000 + 100*block + 4`. Short-record probability is
0.15; long-record probabilities are independently uniform on [0.18,0.22] and
[0.23,0.27] in the two contexts. Remaining probability is medium records. Generating
probabilities are unavailable to the controller. Workload prefixes are indexed
and matched across methods; transport timing is executed afresh.

Each block acquires 100 reactive observations per context, following eight warm-up
records per context. The frozen joint, guard256 and pure priced-marginal controls
receive exactly that evidence, the same source access, variance allocation,
target, risk protection and nominal repayment gate. There is no learned threshold,
MDP or RL decision component. Nominal allowances are **96 and 6144 units/context**,
with a 16-ms unit. The larger cap accommodates the additional audit power needed
with the shorter historical prefix; acquisition still stops at its first passing
gate, and unused allowance is not charged. The declared remaining nominal horizon
is 6000 records. It is not a wall-time or byte-repayment guarantee.

There are **40 contracts, 240 acquisition workflows and 40 immediate-reactive
controls**, or 280 complete jobs. Workflow order is independently shuffled using
seed `15970000 + block`. Each workflow opens verified connections, pays the same
warm-up, runs its qualification or immediate decision, attempts 128 subsequent
records (64/context) with the returned policy and closes both connections.
Fallback and every failure remain in the denominator. The same indexed deployment
workloads and target-mixture choices are supplied across methods.

## Actual expenditure and evidence renewal

Measure acquisition and complete-job elapsed time, controller processing,
bidirectional data-interface bytes, management-message payload, timely records,
cancelled payload and per-path use. Charge startup, warm-up, unsuccessful audits,
overshoot, cancellation and cleanup. Secondary-link bytes sum p2--p4 and provide
a measured proxy for metered-link use; no carrier bill, real tariff or monetary
saving is asserted. Actual bytes and wall time are distinct from nominal units.

Report both compatible routine evidence and fully charged renewal. Renewal adds
measured standing acquisition and topology setup to **every** method, including
immediate reactive. These are two accounting views of one population. Guest boot
is common testbed preparation outside per-job measurements. Configuration
fingerprints include the pipeline window; every block expires the previous epoch.
Such bookkeeping does not prove applicability under unobserved distribution drift.

## Prespecified operational criteria

All criteria are required for the full prospective claim:

1. Constrained acquisition wall time has at least 10% lower observed mean against
   **each** control, with both adjusted paired intervals below zero.
2. Constrained secondary-link acquisition bytes have at least 15% lower observed
   mean against each control, with adjusted paired intervals below zero.
3. Constrained complete-job wall time has at least 5% lower observed mean against
   each control, with adjusted paired intervals below zero.
4. Each of the three larger-allowance cells has a simultaneous one-sided exact
   replacement-success lower bound above 0.90. Allocate 0.05/3; 40/40 successes
   give a lower bound of approximately 0.9027. Joint has no smaller high-budget
   count and no control-only replacement at either allowance. Report all
   discordances; fresh physical executions need not give identical outcomes.
5. The larger-allowance returned-policy comparisons, retaining fallback, show
   lower deployment payload and data-interface bytes per requested record than
   immediate reactive, with adjusted paired intervals below zero. Report service
   risk, timely goodput and size-specific failures alongside this comparison.
6. Every method/allowance cell sends at least 5% of its aggregate transmitted
   interface bytes on **each** of the four paths. Socket checks alone are
   insufficient evidence of active multipath operation.

Paired Student intervals use blocks as replicates and Bonferroni-adjusted 95%
coverage across four contrasts (two allowances, two controls) per endpoint.
Returned-policy comparisons allocate across three methods; immediate-reactive
job comparisons across six method/allowance cells. Context-risk summaries use
fourteen cells and are descriptive, not new deployment guarantees. Percentage
cutoffs refer to observed means; the intervals test the paired cost difference,
not a guaranteed minimum population percentage reduction. No endpoint or path
condition is deleted if a criterion fails.

Report the generous allowance, all actual costs and outcomes, immediate reactive,
renewal-inclusive comparisons, and uncertainty in any measured break-even ratio.
Any lifetime extrapolation remains explicitly conditional on a compatible future
law; only the 128-record jobs are executed. No inference of equivalence follows
from an interval containing zero.

## Assurance and reproducibility

All frozen algorithms and confidence allocations remain unchanged. The 0.04
shared confidence allowance and separate 0.005 continuation-cost allowance
retain their mathematical assumptions. Live kernel timing has persistent state,
so the physical certificates remain nominal. Reset workloads, new connections,
warm-up and acknowledged cancellation do not prove independence or transfer.
The exact-binomial and paired-interval interpretations likewise assume suitable
independent block replication within this controlled design, not a field population.

Freeze source hashes, this protocol and the analysis before confirmation. Retain
all pilots, interrupted attempts and unsuccessful outcomes. Reconstruct workload
indices, raw ACK outcomes, controller updates, ledgers, gate decisions and path
counters. Do not run another physical guest or heavy rendering job concurrently
with the confirmation. The source/API observation counts, not elapsed deadlines,
determine termination; resource and iteration stops remain separately labelled.
