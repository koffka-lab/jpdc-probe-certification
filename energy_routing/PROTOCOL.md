# Prespecified energy-aware routing application

This is a simulation extension, not measured radio energy or a new routing protocol.
The sole algorithmic comparison changes the certificate-acquisition stopping rule.
Residual-energy route selection, node reserves and battery accounting are shared.

## Design frozen after four implementation pilots

60 new contracts use seeds 1931000 through 1931059. Half have benign candidate
receipt risks; half have near-binding candidate risks. Low/medium candidate paths
alternate in pairs, giving 15 contracts in each law/path combination. Every
contract includes five methods at allowances 192 and 6144 per context: pure joint,
guard 256, equally protected priced marginal, skip-small (skip at 192, joint at
6144), and immediate high-path fallback. The 600 one-shot workflows use battery
capacities multiplied by 100 to isolate qualification from early relay exhaustion.
The first 24 contracts additionally execute all ten 16000-request missions with
the unscaled batteries, retaining early service termination: 240 mission workflows.
The missions and snapshots are two evaluations of these contracts, not independent
populations. Four seeds starting 912000 are development pilots and are excluded.

## Paths and batteries

There are three node-disjoint paths, each with three relays. Initial energy vectors
are low [350,500,650], medium [900,1100,1400], high [60000,90000,110000], independently
multiplied by uniform factors in [0.9,1.1]. All quantities are illustrative normalized
energy units. The relay shares of a path transmission are [.5,.3,.2], representing
heterogeneous combined transmit/receive loads. Reserve fractions cycle .10,.20,.35.
This is a balanced setting panel, not a sampled field population. The lower-energy
path is attempted because it has a lower forwarding tariff, not because draining
weak batteries is intrinsically optimal. Its worst-case transaction tariff is 4,
the medium path's is 8, and the high path's is 16. Every source observation costs
1+J(tariff-1), modeling an initial attempt and energy spent on retries/continuation.
Paths are retired when any relay cannot fund a worst-case transmission above its
reserve. The next eligible higher tier is investigated; high is the fallback.
If high cannot fund a protected transmission, service stops and remaining requests
are unserved. No node may fund service traffic below its reserve or below zero.

External traffic debits .08,.10,.01 per relay per service opportunity on low,
medium and high paths, respectively, including retired paths, capped by remaining
energy. This can fully exhaust nodes; it is a separate background ledger. It advances
in packet opportunities, not host wall time. Telemetry costs .01 per relay every
25 opportunities. CPU time is measured and reported; one normalized energy unit
per measured host CPU second is a declared accounting tariff, not calibrated device
power. All baseline acquisition, audit retries, failed acquisitions, routing
telemetry, deployment and background consumption are retained. Controller energy
is charged separately; the controller is not a battery-constrained relay.

## Outcomes, adaptation and protection

Two contexts have initial-failure probabilities uniform [.55,.65] and [.65,.75].
High-path final risks are uniform [.003,.008]; candidate final risks are uniform
[.015,.035] in benign settings or [.28,.34] in near-binding settings. A shared
uniform draw gives K<=J. The target uses the eligible cheaper path with probability
.30 and the high path otherwise. The per-context marginal target is .15. These
probabilities remain fixed while an energy guard declares the path eligible; that
is a model assumption, not a battery-voltage transfer finding. Candidate risk is
not supplied to acquisition decisions. An epoch begins with 200 high-path audit
observations per context, fully charged to high-path batteries, and uses fresh
indexed streams. The gate assumes at most 4000 deployable opportunities, expires
after 4000, and is invalidated when its candidate path is retired. A new low/medium candidate or expiry pays new baseline evidence. Retiring the medium
path returns to the already certified high path without gratuitous renewal; its
existing expiry still applies. Immediate/blanket-skip workflows renew high
evidence on expiry without probing unused candidate paths. Eight adaptive epochs
are allowed; risk .04 and cost .005 allocations are each divided by eight before
the existing bounds. The terminal gate runs before the 300-batch stopping limit.
Hard per-relay launch guards apply to every entire audit batch. Exceeding an epoch
or energy allowance retains the expense and does not authorize an uncertified route.
Routine and renewal-inclusive snapshot costs are both reported. Mission battery
ledgers always charge baseline acquisition; they do not assume free routine energy.

## Comparisons and reporting

Snapshot paired Student intervals allocate .05 across eight comparisons per
endpoint (two laws, two allowances, two primary controls). Report acquisition
energy with and without baseline renewal, replacement discordances and CPU time.
Mission intervals are descriptive, adjusted across sixteen comparisons per endpoint;
report delivered/attempted requests, route counts, service termination, all energy
categories and replacement counts. Endogenous route/epoch counts are not matched
replacement populations, and shorter terminated missions must not be presented as
energy efficiency. Report service energy per delivered request as a diagnostic.
No superiority claim will be imposed after observing this fixed population. Preserve
all failures, unsuccessful pilots and unfavorable comparisons against immediate
operation and blanket skipping. The established MPTCP findings remain separate.

Run `python energy_routing/experiment.py`, then `python energy_routing/analyze.py`
from this directory's parent. NumPy, SciPy and pandas are required.
