# Energy-aware routing: complete application results

This is a finite-battery simulation using illustrative normalized energy units. It does not measure radio power or establish a new routing protocol. The unchanged qualification logic is combined with shared relay-energy guards, low-to-medium-to-high path transitions and charged evidence renewal.

The protocol and implementation were frozen before 60 new contracts: [freeze commit](https://github.com/koffka-lab/jpdc-probe-certification/commit/347e25456ce8bf216bd2cefcd4600d65a54a368e). There are 600 qualification workflows and 240 depletion missions. The latter use the first 24 contracts and are not another independent population. All 4 development pilots and the pre-freeze event-handling repair remain archived.

## Findings

In challenging qualification snapshots at the constrained allowance, joint completion reduces additional acquisition energy by 28.94% against Guard 256 and 26.08% against priced marginal. Adjusted paired intervals exclude zero. Charging baseline renewal reduces these savings to 2.24% and 1.95%. At the larger allowance, the corresponding acquisition saving is about 3.41%, with identical replacement outcomes.

At the same constrained allowance, all three investigators obtain 27 of 30 benign replacements. Blanket skipping obtains none of these replacements. The joint rule loses no replacement obtained by either primary control in any snapshot cell. This does not mean every replacement is worth acquiring in a finite-battery mission. In these missions, immediate high-path operation delivers more requests on average than the investigated alternatives because acquisition and renewal consume limited energy. No universal lifetime or energy-per-delivery improvement is established.

## Qualification snapshots

Each law contains 30 contracts, balanced across low and medium candidate paths. Snapshot batteries are scaled by 100 so the primary comparison isolates qualification cost; depletion missions use the unscaled batteries. Acquisition includes controller time at the declared one-energy-unit-per-host-CPU-second tariff. This is not calibrated device power.

| Law | Allowance/context | Method | Replacements | Additional energy | With renewed baseline |
|---|---:|---|---:|---:|---:|
| Benign | 192 | Guard 256 | 27/30 | 261.509 | 4568.509 |
| Benign | 192 | Immediate high | 0/30 | 0.002 | 4307.002 |
| Benign | 192 | Joint completion | 27/30 | 261.216 | 4568.216 |
| Benign | 192 | Priced marginal | 27/30 | 261.511 | 4568.511 |
| Benign | 192 | Skip small | 0/30 | 0.002 | 4307.002 |
| Benign | 6144 | Guard 256 | 30/30 | 439.471 | 4746.471 |
| Benign | 6144 | Immediate high | 0/30 | 0.002 | 4307.002 |
| Benign | 6144 | Joint completion | 30/30 | 439.473 | 4746.473 |
| Benign | 6144 | Priced marginal | 30/30 | 439.472 | 4746.472 |
| Benign | 6144 | Skip small | 30/30 | 439.473 | 4746.473 |
| Challenging | 192 | Guard 256 | 0/30 | 357.317 | 4606.317 |
| Challenging | 192 | Immediate high | 0/30 | 0.002 | 4249.002 |
| Challenging | 192 | Joint completion | 0/30 | 253.917 | 4502.917 |
| Challenging | 192 | Priced marginal | 0/30 | 343.485 | 4592.485 |
| Challenging | 192 | Skip small | 0/30 | 0.002 | 4249.002 |
| Challenging | 6144 | Guard 256 | 7/30 | 7635.363 | 11884.363 |
| Challenging | 6144 | Immediate high | 0/30 | 0.002 | 4249.002 |
| Challenging | 6144 | Joint completion | 7/30 | 7375.162 | 11624.162 |
| Challenging | 6144 | Priced marginal | 7/30 | 7635.371 | 11884.371 |
| Challenging | 6144 | Skip small | 7/30 | 7375.161 | 11624.161 |

Differences below are joint minus control. Student intervals use paired contracts and allocate 0.05 across eight comparisons per endpoint. A statistically detectable processing difference can be operationally negligible.

| Law | Allowance | Control | Endpoint | Difference [adjusted 95% interval] | Reduction | Lost / gained replacements |
|---|---:|---|---|---:|---:|---:|
| Benign | 192 | Guard 256 | additional_energy | -0.293 [-1.178, 0.591] | 0.112% | 0 / 0 |
| Benign | 192 | Guard 256 | total_acquisition | -0.293 [-1.178, 0.591] | 0.006% | 0 / 0 |
| Benign | 192 | Priced marginal | additional_energy | -0.295 [-1.179, 0.590] | 0.113% | 0 / 0 |
| Benign | 192 | Priced marginal | total_acquisition | -0.295 [-1.179, 0.590] | 0.006% | 0 / 0 |
| Benign | 6144 | Guard 256 | additional_energy | 0.002 [0.001, 0.002] | -0.000% | 0 / 0 |
| Benign | 6144 | Guard 256 | total_acquisition | 0.002 [0.001, 0.002] | -0.000% | 0 / 0 |
| Benign | 6144 | Priced marginal | additional_energy | 0.001 [0.001, 0.002] | -0.000% | 0 / 0 |
| Benign | 6144 | Priced marginal | total_acquisition | 0.001 [0.001, 0.002] | -0.000% | 0 / 0 |
| Challenging | 192 | Guard 256 | additional_energy | -103.400 [-122.211, -84.589] | 28.938% | 0 / 0 |
| Challenging | 192 | Guard 256 | total_acquisition | -103.400 [-122.211, -84.589] | 2.245% | 0 / 0 |
| Challenging | 192 | Priced marginal | additional_energy | -89.568 [-104.680, -74.457] | 26.076% | 0 / 0 |
| Challenging | 192 | Priced marginal | total_acquisition | -89.568 [-104.680, -74.457] | 1.950% | 0 / 0 |
| Challenging | 6144 | Guard 256 | additional_energy | -260.201 [-457.288, -63.113] | 3.408% | 0 / 0 |
| Challenging | 6144 | Guard 256 | total_acquisition | -260.201 [-457.288, -63.113] | 2.189% | 0 / 0 |
| Challenging | 6144 | Priced marginal | additional_energy | -260.209 [-457.296, -63.123] | 3.408% | 0 / 0 |
| Challenging | 6144 | Priced marginal | total_acquisition | -260.209 [-457.296, -63.123] | 2.190% | 0 / 0 |

## Battery-depletion missions

Each method faces 16000 requested packets, but protected service stops when the high fallback cannot be funded or its required baseline cannot be renewed. Unserved requests remain counted. Low and medium paths are retired at a bottleneck relay reserve; external traffic can subsequently exhaust their nodes. Expired or retired-candidate certificates cannot authorize deployment.

| Law | Allowance | Method | Delivered | Attempted | Low / medium / high packets | Audit energy | Renewal energy | Service energy / delivered |
|---|---:|---|---:|---:|---|---:|---:|---:|
| Benign | 192 | Guard 256 | 7524.33 | 7572.25 | 101.3 / 129.2 / 7341.8 | 545.17 | 14155.00 | 12.633 |
| Benign | 192 | Immediate high | 7671.17 | 7714.67 | 0.0 / 0.0 / 7714.7 | 0.00 | 9790.00 | 12.137 |
| Benign | 192 | Joint completion | 7524.33 | 7572.25 | 101.3 / 129.2 / 7341.8 | 545.17 | 14155.00 | 12.633 |
| Benign | 192 | Priced marginal | 7524.33 | 7572.25 | 101.3 / 129.2 / 7341.8 | 545.17 | 14155.00 | 12.633 |
| Benign | 192 | Skip small | 7671.17 | 7714.67 | 0.0 / 0.0 / 7714.7 | 0.00 | 9790.00 | 12.137 |
| Benign | 6144 | Guard 256 | 7490.75 | 7538.33 | 71.2 / 128.8 / 7338.2 | 888.67 | 14155.00 | 12.718 |
| Benign | 6144 | Immediate high | 7671.17 | 7714.67 | 0.0 / 0.0 / 7714.7 | 0.00 | 9790.00 | 12.137 |
| Benign | 6144 | Joint completion | 7490.75 | 7538.33 | 71.2 / 128.8 / 7338.2 | 888.67 | 14155.00 | 12.718 |
| Benign | 6144 | Priced marginal | 7490.75 | 7538.33 | 71.2 / 128.8 / 7338.2 | 888.67 | 14155.00 | 12.718 |
| Benign | 6144 | Skip small | 7490.75 | 7538.33 | 71.2 / 128.8 / 7338.2 | 888.67 | 14155.00 | 12.718 |
| Challenging | 192 | Guard 256 | 7481.83 | 7527.50 | 0.0 / 0.0 / 7527.5 | 715.00 | 12937.50 | 12.593 |
| Challenging | 192 | Immediate high | 7756.08 | 7802.83 | 0.0 / 0.0 / 7802.8 | 0.00 | 9685.00 | 12.013 |
| Challenging | 192 | Joint completion | 7506.83 | 7552.58 | 0.0 / 0.0 / 7552.6 | 522.58 | 12937.50 | 12.559 |
| Challenging | 192 | Priced marginal | 7481.83 | 7527.50 | 0.0 / 0.0 / 7527.5 | 690.08 | 12937.50 | 12.590 |
| Challenging | 192 | Skip small | 7756.08 | 7802.83 | 0.0 / 0.0 / 7802.8 | 0.00 | 9685.00 | 12.013 |
| Challenging | 6144 | Guard 256 | 7506.83 | 7552.58 | 0.0 / 0.0 / 7552.6 | 859.25 | 12937.50 | 12.604 |
| Challenging | 6144 | Immediate high | 7756.08 | 7802.83 | 0.0 / 0.0 / 7802.8 | 0.00 | 9685.00 | 12.013 |
| Challenging | 6144 | Joint completion | 7506.83 | 7552.58 | 0.0 / 0.0 / 7552.6 | 859.25 | 12937.50 | 12.604 |
| Challenging | 6144 | Priced marginal | 7506.83 | 7552.58 | 0.0 / 0.0 / 7552.6 | 859.25 | 12937.50 | 12.604 |
| Challenging | 6144 | Skip small | 7506.83 | 7552.58 | 0.0 / 0.0 / 7552.6 | 859.25 | 12937.50 | 12.604 |

Service energy per delivered request is a ratio of means and includes baseline, audits, telemetry, deployment and controller accounting; background energy is separate. The full total-energy ledger is in mission_summary.csv. Paired mission intervals in mission_contrasts.csv are descriptive and adjusted across sixteen comparisons per endpoint. Replacement counts are endogenous to battery-triggered epochs and must not be interpreted as matched admission populations.

| Law | Allowance | Comparator | Joint-minus-control delivered requests [adjusted interval] |
|---|---:|---|---:|
| Benign | 192 | Guard 256 | 0.00 [0.00, 0.00] |
| Benign | 192 | Priced marginal | 0.00 [0.00, 0.00] |
| Benign | 192 | Skip small | -146.83 [-297.66, 3.99] |
| Benign | 192 | Immediate high | -146.83 [-297.66, 3.99] |
| Benign | 6144 | Guard 256 | 0.00 [0.00, 0.00] |
| Benign | 6144 | Priced marginal | 0.00 [0.00, 0.00] |
| Benign | 6144 | Skip small | 0.00 [0.00, 0.00] |
| Benign | 6144 | Immediate high | -180.42 [-343.79, -17.05] |
| Challenging | 192 | Guard 256 | 25.00 [-69.14, 119.14] |
| Challenging | 192 | Priced marginal | 25.00 [-69.14, 119.14] |
| Challenging | 192 | Skip small | -249.25 [-468.22, -30.28] |
| Challenging | 192 | Immediate high | -249.25 [-468.22, -30.28] |
| Challenging | 6144 | Guard 256 | 0.00 [0.00, 0.00] |
| Challenging | 6144 | Priced marginal | 0.00 [0.00, 0.00] |
| Challenging | 6144 | Skip small | 0.00 [0.00, 0.00] |
| Challenging | 6144 | Immediate high | -249.25 [-468.22, -30.28] |

## Example transition trace

The first prespecified contract, joint rule, allowance 192, provides an illustration; it is not selected for best performance.

| Packet opportunity | Event | Candidate |
|---:|---|---|
| 0 | candidate_change | low |
| 191 | candidate_change | medium |
| 191 | certificate_invalidated_energy | medium |
| 609 | candidate_change | high fallback only |
| 609 | certificate_invalidated_energy | high fallback only |

Recorded packet routing totals are [60, 138, 5855] for low, medium and high paths, respectively. Service ends after 6053 attempts with reason `fallback_energy`. The raw records retain every relay's initial and final energy and each acquisition epoch.

## Assurance and scope

The per-epoch risk allocation is 0.04/8 and the continuation-cost allocation is 0.005/8; at most eight adaptive epochs are permitted. Stable conditional receipt laws above the reserve threshold, exact energy accounting and isolated path resources are simulation assumptions. Actual battery voltage, interference, mobility, energy harvesting, sleep scheduling and link-layer details are not modeled. The internal generator label near_binding means the harder candidate case; mixture risks are about 0.09–0.11, not asymptotically at 0.15.

Validation regenerated 792,724 audit observations across 1,302 acquisitions and verified energy partitions to maximum error 8.76e-08. Every live mission checks per-relay launch reserves and certificate expiry before transmission. Count/seed/cost reconstruction is independent of the acquisition choice; it does not independently reimplement all bound mathematics.

The added application establishes a conditional investigation-energy advantage and illustrates why reserve-aware switching alone does not guarantee a lifecycle gain. It complements the measured MPTCP study; it does not turn its nominal physical certificates into a production guarantee.
