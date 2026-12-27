# Exact restricted and flexible control study

This local design note precedes the first Bellman run. This is a constructed sensitivity analysis. It is neither a prospectively registered trial nor another release sample.

Use two endpoints A and B, independent Bernoulli outcomes given the label and a unit charge per call. All policies begin after 32 routed calls, alternating A,B with no failures. The history has positive probability under every design. Prices and horizons exclude this common historical cost. Keep every local success and check after each call. Check the pool after every h routed calls including the history. Retain every crossing permanently. Use Jeffreys mixture endpoints with the paper's two-endpoint thresholds and errors. Require pooled .15 at .025 and both local .25 at .0125 apiece. A pooled action commits before observing its independent random label, then updates the pool and that endpoint. A directed action advances only its own local test.

Cross additional call caps 16, 20, 26, 28 with h in {1,16} and the following (probability of routing to A, failure probabilities A and B).

|Case|wA|pA|pB|
|---|---:|---:|---:|
|I|.50|.05|.10|
|II|.75|.01|.20|
|III|.75|.02|.30|
|IV|.50|.15|.15|
|V|.25|.02|.20|

Cases I and II meet all limits. III violates a local limit. IV lies on the pooled boundary and V violates the pooled limit. The chosen caps straddle the local one-failure completion count and the first available pooled checkpoint at h=16.

Use exact finite-horizon Bellman recursion on known laws for each of two policy classes and two objectives. Both may abandon at any point or choose an endpoint after pooled success. The restricted class must route until pooled success if continuing. The flexible class may freely interleave targeted and pooled calls. Optimize (i) qualification probability, breaking ties by smaller expected expenditure, and (ii) expected qualification reward of 100 minus additional charges, breaking ties by greater qualification probability. Keep the first maximizing action in the order stop, pool, A, B. Compare only like objectives. Report gaps including zeros. The practical controls route throughout, switch at pooled success, target B once before switching, or alternate B and pool beginning with B while B remains unresolved, then switch. Direct each switched call to the greatest optimistic local deficit, breaking ties toward A. Stop each practical control on qualification or if even a best-case label and outcome sequence cannot qualify. No control can see future labels.

Calculate exact probabilities and mean charges on CPU. Check the reported Bellman values by propagating occupancy forward under selected actions. Cross-check crossings via independent arithmetic and test the nesting inequalities and cap restrictions. Retain all cases with decimal summaries and exact fractions. Interpret conditional values separately from repeated-sampling coverage.
