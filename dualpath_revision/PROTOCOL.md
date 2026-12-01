# Frozen dual-path audit-resource and evidence-renewal experiment

Purpose: test whether joint certificate completion saves measured backup-link
traffic against guarded threshold and pure priced-marginal stopping, preserves
replacement outcomes, and remains useful when evidence renewal is charged.

This is a controlled single-host dual-path execution experiment. Kernel MPTCP is
unavailable and network interface configuration is disallowed in this environment.
Two separate TCP relay processes, FIFO service queues and receiver processes are
used. This is application-controlled failover/redundant routing, not MPTCP and not
two physical WANs. Each actually delivered 4-KiB telemetry frame is hashed by the
receiver and acknowledged; the gateway verifies the ACK digest. Dropped frames
produce no receiver ACK. No precomputed failure bit is returned to the controller.
All offered backup frames, including erased and redundant copies, are charged.
Headers/control ACKs are separate from payload counters; no carrier invoice or
network-energy measurement is claimed.

Operational interpretation: a gateway already collects receipt histories while
running its reactive policy. Compatible recent histories can be used for candidate
qualification without generating another standing audit. The reactive continuation
launches a fixed batch of seven redundant backup frames before acknowledgements;
the candidate continuation launches one. Both methods have the same two paths,
target and complete observation capability. This fixed policy pair is not asserted
to be an optimal routing design. The cheaper candidate is mixed with probability
0.4; the per-context risk requirement remains 0.15.

The primary queue serves 125 MiB/s and the backup queue 32 MiB/s through application
pacing. These are service allocations, not measured LTE throughput. Initial missing
histories have independent Bernoulli probabilities p in [.65,.85]. Required recovery
can share a common iid shock across contexts (mixture probability .5); the local
component couples a primary loss with recovery difficulty. Baseline marginal risks
are [.02,.035] and cheap-continuation risks [.16,.24]. Independence across contexts
is not assumed for the risk confidence union. Initial-history randomness remains
conditionally independent so the pooled acquisition-cost argument applies. Natural
queue-dependent failures, changing laws and temporal persistence are not certified
by this controlled experiment.

Forty independently generated blocks (seeds 9200000 + 10*b + mode) each contain two
configuration epochs and two acquisition allowances. Mode 0 uses 1,000 physically
executed routine reactive observations per context, C=8. They are logged in a full
historical-cost ledger and shared fairly by all controls. The incremental optional
audit ledger does not bill that same historical workload a second time. Mode 1
changes the outcome-law/configuration fingerprint and expires the old evidence.
The old cache must be rejected, and all new baseline acquisition, initialization,
bytes and elapsed time are included as renewal expenditure. Unsuccessful baseline
admissions and failed candidate investigation are retained.

The two optional allowances are 192 and 3,072 normalized frame units/context.
The small allowance is 6 MiB total offered payload across the two paths. The large
allowance is 96 MiB. Every history costs one primary frame and, when missing,
seven or one backup frames. The remaining nominal deployment horizon is ten times
the allowance, as in the frozen controller. The gate is not a wall-time guarantee.
The large allowance was specified before this new study to examine preservation
of useful replacements with more headroom than the earlier physical pilot.

Methods: unchanged pure joint completion; guard256; pure priced-marginal completion.
They share source allocation, confidence/error protection, target, budgets, fallback
and the repayment condition. The six allowance-method combinations are randomly
ordered within each epoch. They execute fresh optional traffic against the same
indexed physical fault streams. Candidate evidence is not discarded within a
workflow. Allowance settings are counterfactual experimental comparisons, not a
requirement to reacquire already valid evidence in production.

Primary endpoint: measured offered backup payload bytes, with failed investigations
and redundant copies included. Secondary endpoints: optional wall time, total new
expenditure including renewal, offered primary bytes, forwarded bytes and worker
processing. Compare joint with each control in each of four epoch/allowance cells;
eight contrasts receive Bonferroni 95% paired t intervals per endpoint. A block is
the replicate. Report all cells and pooled results, including added controller cost
when no saving occurs. Success is not claimed from failure to reject a difference.

Prospective success criteria: constrained warm-epoch backup reduction of at least
15% against each control, both adjusted paired backup intervals below zero, no
reference replacement lost in either epoch, and simultaneous one-sided exact 95%
lower bounds above .90 for joint replacement success in the two larger-allowance
cells (error .05/2 each). Failure of any criterion remains reported.

Renewal sensitivity: report rho in {0,.01,.05,.10,.25,1}. For every value mix measured
warm optional costs with measured new-epoch costs including its full renewal. Also
report historical-plus-optional costs separately. Compute the renewal-frequency
boundary for a 10% resource saving as an interpretation, with paired block bootstrap
uncertainty; do not infer actual evidence lifetime from this calculation. A snapshot
fingerprint and expiry test establish bookkeeping, not transfer of a reliability
law. Immediate reactive operation has zero optional investigation and is retained
as the economic alternative; this study does not claim always investigating beats it.

Development: the previous single-path pilot and diagnostic records remain public.
Only a transport smoke test on seed 9209990 was used for this implementation.
No new confirmation block has been inspected before freezing this protocol and code.
All observations, traces, checks, unsuccessful outcomes and exact freeze versions
will be retained in the public supplement.
