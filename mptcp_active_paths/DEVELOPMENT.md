# Active-path workload development

The paced-record confirmation in `mptcp_acquisition` establishes all requested
MPTCP subflows, but its per-interface counters show almost all payload using the
primary path. That study is retained in full. It cannot establish a benefit from
simultaneously using multiple data paths.

This separate development test replaces per-chunk stop-and-wait with a bounded
window of outstanding chunks and an independent ACK reader. It keeps actual
MPTCP sockets, framing validation, digest checks, deadline decisions, acknowledged
cancellation and full expenditure measurement. It does not inject outcome bits.
The receiver still commits only complete records. Outstanding chunks are drained
and charged before a partial record is cancelled.

The first pilot uses a 32-chunk window and payload sizes proportional to path
count. This keeps offered bulk data per configured path comparable. Deadlines
are 256 ms and 64 ms with a 16-ms initial history. The aim is first to check
whether payload actually reaches several subflows, then whether the risk/cost
tradeoff permits meaningful certification acquisition. A larger window alone is
not a novel algorithm, and throughput is not assumed to increase with path count.

The original joint, guarded-threshold and priced-marginal controllers are copied
unchanged. No active-path execution is run concurrently with the paced-record
confirmation. Pilot output is development evidence; it cannot replace or be
pooled with the preceding frozen population. Any subsequent confirmation must
freeze its own source, design and success criteria before acquisition. Earlier
certificates cannot be reused across this change in application pacing.
