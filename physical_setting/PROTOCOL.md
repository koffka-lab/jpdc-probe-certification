# Live TCP acquisition feasibility: fixed before acquisition

Purpose: identify whether avoidable certification investigation consumes measured
gateway service and transferred bytes while preserving replacement outcomes.
This is a controlled, single-host execution experiment, not a field deployment,
not a natural-outage measurement, and not an independent validation of deployment
reliability. It does not modify the submitted manuscript automatically.

Operational setting: an already operating industrial telemetry gateway evaluates
a candidate participation policy using eight receipt contexts. Standing evidence
about the unchanged reactive configuration is shared fairly. Each test transfers
32-KiB telemetry frames from separate sender processes over real TCP connections.
The traffic is paced at 100 MiB/s by the sending application, approximating a
gateway service allocation below nominal gigabit capacity. This is not a Reno/BBR
experiment and does not reproduce a wireless channel. Missing-stratum faults are
injected using a fixed indexed Bernoulli law; failures are detected from received
stratum masks. Payload transfer and gateway hashing are executed, not estimated.

Twelve independent blocks use seeds 8800004 + 100*b, b=0,...,11. All use the prior
mixture-shift law with 8 contexts, 1,000 baseline observations per context and
action tariffs (8,2), now interpreted as numbers of physical frames. Two optional
allowances, 192 and 1,536 units/context, distinguish constrained and adequately
funded investigation. Their remaining nominal horizons are 10 times the total
allowance, as in the existing controller. No wall-time repayment guarantee follows.

Compare the unmodified pure joint rule against guard256 and the equally protected
pure priced-marginal rule. Source allocation, certificates, fallback, target, and
economic gate are unchanged. All six workflow/allowance pairs are randomly ordered
within a block. Each executes its own optional transfers with shared indexed fault
prefixes. Standing evidence is physically acquired once per block; each fresh-cost
comparison charges that complete baseline, initialization and controller overhead.
The optional comparison is appropriate only while the standing evidence remains
valid. No evidence is carried across changed network configurations or blocks.

Primary endpoints: paired optional elapsed wall time, including all gateway/controller
processing, and actual application payload bytes. Report both controls separately,
all 12 blocks and all unsuccessful investigations. Four contrasts (two allowances
times two controls) receive Bonferroni 95% paired t intervals per endpoint. Also
report total fresh acquisition wall time, baseline fraction, worker CPU and whether
any reference replacement is lost. Do not select only successful pairs. Twelve
blocks cannot establish a 0.90 replacement-probability requirement at conventional
confidence; outcome preservation here is an observed feasibility result.

The benchmark constitutes evidence of the acquisition-cost mechanism only. Strong
publication claims require confirmation across real device/network conditions,
natural timing failures, evidence expiry and an immediate-reactive comparator.
Immediate reactive operation incurs zero optional investigation, and is retained
as the economic reference, not claimed to be beaten by an investigation campaign.

Development disclosures: design_diagnostic.json contains checks at 2,8,32 contexts
with the original laws. design_diagnostic2.json checks a shorter standing history
and integer frame tariffs. Baseline-shift cases failed admission there and remain
recorded; this feasibility test deliberately targets the mixture-shift setting.
There is no claim of an independent choice of environment. The new block outcomes
have not been inspected before this protocol/code freeze.
