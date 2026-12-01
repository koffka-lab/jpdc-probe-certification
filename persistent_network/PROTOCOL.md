# Persistent-network qualification and service protocol

## Research question and scope

Does the previously frozen pure joint stopping rule reduce the expense of a
commissioned qualification task against guard256 and pure priced-marginal
stopping when audits and useful service share continuously evolving kernel
MPTCP queues? Can it retain replacement outcomes without worsening service?
This is a new, small controlled execution study, not a replacement for the
forty-contract active-path study and not a native hardware or production test.

The unchanged active-path controller is copied byte-for-byte. All methods use
identical action access, variance allocation, target, risk formulas, deadlines,
resource allowances and epoch-expiry rules. The new components are the workload
driver, concurrent service and network accounting. There is no RL, MDP or
learned stopping component in the executed controller.

## Runtime and continuous state

Use Linux 6.12.117+deb13-amd64 in QEMU 10.0.13 TCG, two vCPUs and 768 MiB RAM.
Four veth pairs connect client and server namespaces, each shaped once to
32 Mbit/s and 0.2 ms one-way delay. Check four MPTCP subflows and reject TCP
fallback. Two audit connections and two service connections remain open for
the whole mission. Qdiscs and namespaces are created only between independent
workflow executions, never between audits, batches, renewal epochs or policy
changes. Service arrivals, queueing and transport progress continue during
audits, host controller computation and waits for the next renewal boundary.

The receiver uses the existing 4096-byte chunk framing, SHA-256 ACKs, 32-chunk
send window and acknowledged discard of incomplete records. Draining the
outstanding chunks of one logical record is a transport obligation, not a
network reset; other connections continue to queue and send. No packet-loss
bits or Bernoulli receipt outcomes are synthesized. Every .25 seconds, a
common observer records qdisc backlogs, application queue lengths and interface
counters. Its overhead is present for all workflows and in total job time.

## Population and missions

Twelve fresh paired blocks, seeds 27013000+block, alternate light and busy
arrival schedules: six blocks per schedule. Each block executes joint,
guard256 and pure priced marginal at 96 and 6144 nominal units per context,
plus immediate baseline with no optional investigation: 84 missions total.
Order is shuffled independently with seed 27014000+block. Do not run another
guest or heavy rendering workload during confirmation.

Each mission lasts 40 seconds of scheduled service, comprising two 20-second
evidence epochs, plus setup and any final drain/cleanup. Service requests arrive
every .025 seconds (light, 1600 requests) or .005 seconds (busy, 8000 requests),
alternating the two contexts. Indexed sizes and policy randomization are common
across methods within a block; actual execution timing and receipts are newly
measured, not forced to match. Record sizes are 1, 4 and 32 chunks. Short-record
probability is .15. The two long-record probabilities are drawn independently
from [.18,.22] and [.23,.27] using seed 27012000+block; the remainder is medium.
These parameter choices are workload design, not evidence of field prevalence.

The initial history deadline is .016 seconds. Baseline and cheaper deadlines
are .256 and .064 seconds (tariffs 16 and 4), and the fixed target chooses the
cheaper action with probability .30. Service deadlines are measured from the
scheduled arrival, so application waiting counts. Expired queued requests are
recorded as failed without transmission. Delivered and timely delivered bytes
are separate endpoints; partial records count as traffic, not useful delivery.

## Renewal, protection and stopping

Each epoch buys 100 baseline observations per context under concurrent service.
Each method pays its own actual renewal; there is no shared cached evidence or
reuse ledger. Epoch 2 obtains fresh records while all network and queue state
persists. Evidence from epoch 1 is unavailable to its decisions. At expiry,
service returns to baseline regardless of whether host processing is delayed.

The controller retains the original .04 shared risk/gain allocation and .005
continuation-cost allocation **per epoch**, with .04/(3C) per retained mean and
.005/(301*10) per checkpoint/price. These are identical for all controls. Two
epochs do not receive a new mission-wide .04 guarantee: even under the original
law assumptions, a union bound would allocate .08 and .01, respectively.
Persistent queue dependence and controller-induced load need not satisfy those
law assumptions. Accordingly gate passage is a nominal qualification outcome,
not a validated guarantee for the persistent service process. The experiment
measures this transfer boundary rather than assuming it away.

The operator stipulates 6000 remaining nominal rounds for the repayment gate;
the actual mission is only the scheduled 40 seconds. The unchanged rule permits
up to 300 optional batches and fifty observations per active context. In
addition, a common operational wrapper stops launching individual audit records
when the epoch ends. An in-flight record is drained and fully charged. Partial
batches, time-window termination and certificates that expire before use are
retained. No data or queued traffic is reset at this boundary. Lack of baseline
admission precludes replacement but does not erase observed incumbent service;
that continued service is not represented as certified.

## Charged quantities and comparisons

Qualification wall time includes topology/connection startup, each actual
baseline renewal, all optional audits, failed or partial attempts, controller
processing, management exchanges and decision bookkeeping. Service runs
concurrently, so these seconds are not added again to total job time. Report
the latter separately, including final drain and cleanup. Guest boot is common
testbed preparation outside per-mission accounting. Report nominal acquisition,
audit payload, all/secondary interface traffic, host controller/orchestration
time and queue measurements as separate resource quantities. Interface traffic
combines audit and service and is not mislabelled as audit-only bytes.

Primary contrasts are joint minus each investigating control at each allowance,
both across the balanced twelve-block design and separately by load. Use paired
Student intervals, Bonferroni .05/12 per endpoint (two controls, two allowances,
three strata). Blocks are the replicates; epochs and requests are not independent
replicates. Immediate-service contrasts use .05/6 per endpoint. Report absolute
differences and ratios of mean costs, with all failed investigations retained.
The balanced average describes this design, not an unknown workload population.

A favorable operational finding requires all of: at least 5% mean reduction in
renewal-inclusive qualification wall time against each control in the pooled
96-unit condition, both adjusted paired cost intervals below zero, no
control-only usable replacement at either allowance, at least one useful
replacement, and service noninferiority against both controls at both allowances.
For the latter, require the adjusted upper bound on deadline-failure-rate
difference below .01 and the adjusted lower bound on timely-byte-fraction
difference above -.05. These are declared research tolerances, not validated
operator preferences. Report every component even when the conjunction fails.
No high replacement-success probability is inferred from this small population.

## Development and verification

The first two pilot blocks use a .004-second unit and ten-second epochs. They
expose widespread baseline failure and incomplete renewal. Retain them as
development; they do not contribute to confirmation. The final design restores
the prior study's .016-second unit and allows twenty seconds per renewal epoch.
The smaller record sizes are retained. A second pilot verifies this setup;
neither pilot is included in the twelve fresh blocks. No primary criterion is
changed after confirmation starts.

Freeze this protocol, executed sources, analysis and dependency hashes before
confirmation. Retain all pilot and confirmation outcomes, interruptions and
failures. Reconstruct workload indices, ACK-derived failure flags, expenditures,
admission, policy changes, expiry and service accounting. Verify that the
executed controller matches the prior source and that namespaces/qdiscs are
not re-created within a mission. Runtime binary hashes are recorded separately;
third-party binaries are not redistributed.
