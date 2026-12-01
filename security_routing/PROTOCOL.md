# Security-aware route qualification: frozen simulation protocol

## Decision and scope

An externally commissioned route investigation must use an agreed certificate
before a lower-cost continuation can replace part of a robust fallback. This study
compares the cost of completing or abandoning that request. It does not assume the
request should always have been commissioned. Immediate robust operation and
blanket small-allowance skipping remain explicit controls. Attack inputs are
synthetic numerical loads; no network attack is generated.

## Freeze and populations

Three implementation pilots use seeds 2912000--2912002. The final code, analysis
and this protocol are hashed and publicly committed before confirmation. Forty-eight
fresh contracts use 2931000--2931047: sixteen each benign, congested and frequently
unreachable, balanced across low/medium candidate bundles (eight each). Five methods
(joint, guard256, priced_marginal, skip_small, immediate) at allowances 192 and 6144
per context give 480 snapshot workflows. The first 24 contracts additionally run
8000-request persistent-attack missions for all ten workflows: 240 missions. These
are not 240 independent environments, nor independent of the snapshots. Mission
stage configuration is common across snapshot-law labels. Retain all outcomes.

## Routing and threat model

Three alternative continuation bundles have one, two and three node-disjoint lanes,
each containing three relays. A bundle succeeds if any lane meets its deadline.
These model increasing fault tolerance, not an implemented routing protocol. A
shared initial attempt fails with probability p_c drawn uniformly from [.55,.65]
and [.65,.75] for two contexts. On initial success no continuation is required;
otherwise the selected bundle is attempted. Full transaction tariffs are 4,8,16.
Actual cost is 1+J(tariff-1), charging failed continuations. Forwarding-copy counts
are a separate diagnostic (initial attempt plus three relay copies per lane when
J=1). A target randomizes .30 to its candidate and .70 to robust high.

Each independent reset audit draws a bundle outage and independent relay overloads.
A relay overload is a twelve-unit burst into an empty sixteen-unit queue with
four-unit/slot service, exceeding the two-slot continuation deadline. A three-relay
lane fails if any relay is overloaded. With relay attack probability d, L lanes,
and bundle outage probability o, final reset risk is
p_c [o+(1-o)(1-(1-d)^3)^L]. The controller does not observe these true probabilities.
Benign relay probabilities are [.018,.024], [.035,.045], [.012,.018] for low,
medium, high, multiplied by independent Uniform(.9,1.1). Outage probabilities are
[.005,.008], [.003,.005], [.001,.002]. Congested low/medium relay probabilities are
[.23,.27] and [.33,.37], multiplied by Uniform(.95,1.05). The frequently-unreachable
case replaces candidate outage probabilities by [.88,.94]. Robust high is unchanged.
This threat boundary does not cover simultaneous sustained loss of the fallback,
adaptive adversarial poisoning, authentication failures or Byzantine observations.

## Protected qualification and cost

Every epoch buys 200 high observations per context. Baseline renewal, optional
audits, unsuccessful attempts and measured host CPU are charged. One accounting
unit per CPU second is a declared tariff, not measured network wall time or energy.
Shared time-uniform risk allocation .04/8 and continuation-cost allocation .005/8
protect at most eight audit epochs. Risk target .15, target mixture .30, variance
allocation and all economic gates are shared. Only stopping changes. The terminal
gate precedes the 300-batch limit. All methods receive the same indexed observation
streams; no policy observes unexecuted outcomes. Snapshots use a 4000-opportunity
repayment horizon. Every costly observation fits the optional cap before launch.
Report additional and full-renewal costs separately without treating them as new
populations. Skip-small uses immediate high at 192 and joint at 6144.

## Persistent-attack missions

Four 2000-slot security configurations apply: benign; low unavailable and medium
congested; medium unavailable and low congested; benign recovery. The declared
configuration is known at boundaries. The common candidate rule chooses medium
in the low-outage stage, otherwise low. Every method renews evidence every 1000
slots, also invalidating old target certificates; all eight renewals are charged.
An unadmitted baseline yields unserved requests until the next renewal. Shared
candidate selection is not a new intrusion detector or optimal failover policy.

Actual mission relay attacks persist with departure probability .125 and arrival
probability d*.125/(1-d), yielding stationary marginal d at fixed context. Every
slot drains four queue units, then adds six per active attacked node and one
background unit with probability .2, capped at sixteen. A selected continuation
adds one unit per relay in each lane; it misses the deadline if all lanes have a
relay needing more than two slots or overflow. Hard outages defeat every lane of
that bundle. Queue backlog persists through stage changes; attack occupancy is
initially zero. Initial-attempt successes bypass continuation.

The missions deliberately differ from reset audits: serial dependence, residual
backlog and changing context can alter the outcome law. Certificates are nominal
for mission service; only reset-episode risk has the stated protection. Report
delivered, failed and unserved requests, deadline/overflow/unreachable failures,
maximum failure runs, queue occupancy, route counts, acquisition and total cost.
Audit jobs run in separate reset test windows, not in mission queues. Their expense
is charged but service slots do not advance during them. Therefore these are
resource-accounting missions, not end-to-end latency or live-attack measurements.

## Analysis

Reconstruct every sampled count and cost from indexed random streams; check all
ledger sums, caps, route counts and stale-certificate guards. Snapshot paired
Student intervals allocate .05 across twelve comparisons per endpoint (three laws,
two allowances, two strong controls). Report paired replacement losses/gains.
Mission descriptive paired intervals allocate .05 across eight comparisons per
endpoint (two allowances, four controls), with contract as independent unit.
Report all effects even if unfavorable or inconclusive. No result-driven parameter
search, discarded contracts or post-outcome superiority criterion is permitted.
