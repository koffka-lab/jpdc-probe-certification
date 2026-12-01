# Acquisition MDP: formulation and unsuccessful rollout extension
The state comprises action counts $n_{ci}$, missing-history counts $j_{ci}$, failures $k_{ci}$, running confidence intersections, accumulated nominal expenditure, elapsed computation, remaining optional allowance and the fixed deployment horizon. Including the intersections is necessary because current counts alone do not recover earlier interval intersections. An acquisition action specifies a source vector and a guarded batch size. Terminal actions retain the reactive fallback or deploy the fixed replacement. Deployment is available only when every conditional risk upper bound passes and the lower-bounded expected saving repays all optional acquisition and actual computation. The horizon means remaining deployable rounds *after* acquisition.

For a known applicable outcome law $\theta$, this defines a finite-horizon acquisition MDP. Let $S$ denote sunk optional expenditure, $g_\theta$ the target's mean per-round saving, $K$ the next acquisition and computation cost, and $h$ remaining acquisition decisions. With fallback value zero, its incremental-value recursion is

$$

 V_h(s)=\max\left\{0,\;\mathbf{1}_{\mathcal D(s)}L g_\theta,\;
       \sup_{v\in\mathcal A(s)}\mathbb{E}_\theta[-K(s,v)+V_{h-1}(s')]\right\},

$$

where an unavailable deployment action is omitted, $\mathcal D(s)$ requires the statistical and repayment gates (including $S$), and at $h=0$ only terminal actions remain. The zero option concerns future incremental value: previously spent resources remain fully charged. Uncertain laws turn exact planning into a learning problem. MDP experimental design and joint design--stopping formulations already exist (Blau et al., ICML 2022; Cheng and Huan, arXiv:2509.21734v3); neither the MDP label nor Bellman's recursion supplies the novelty here.

Our implementation is a fitted-model, receding-horizon approximation, not a solution of the optimal unknown-law MDP. At each planning call it estimates missing probability by $(\sum_i j_{ci}+1/2)/(\sum_i n_{ci}+1)$ and conditional failure given missing by $(k_{ci}+1/2)/(j_{ci}+1)$. These joint-law parameters remain fixed within that lookahead; simulated observations update the confidence state and source decisions. It evaluates variance and deficit continuation policies using eight paired Monte Carlo trajectories over at most 32 future batches. Every simulated acquisition recomputes the separable source search and exact confidence intersections. Truncated paths end at fallback; the empirical mean of successful deployment savings minus future acquisition is the action value. Both nonpositive values trigger fallback; otherwise the better continuation is used. Real risk and repayment gates take precedence and return the first passing target.

Sparse plug-in models can stop prematurely when one of many contexts appears infeasible. The frozen implementation therefore begins with diagnostic variance acquisition, permits MDP calls only after every unresolved context has 200 cheaper-action observations, and replans every four actual batches. This choice was made in development; failed earlier sparse-rollout designs remain in the archive. It is a practical stabilization, not a proof of statistically optimal stopping. The planner uses measured-so-far computation in its simulated gate but does not forecast all future planning overhead. Actual elapsed computation, including unsuccessful planning, is charged and the final gate is checked again. Model bias, finite rollout depth and omitted future computational forecasts can still waste resources or miss useful replacements.


## Observed limitation

In the final favorable 2048-context campaign at a remaining horizon of 15360000 rounds, both fitted-MDP variants returned 0/80 replacements, versus 80/80 for both variance workflows. This extension is retained as an unsuccessful ablation, not as the proposed default method. The frozen decisions, all costs and failures are unchanged. Reinforcement learning was not evaluated.

## Established foundations

- T. Blau, E. V. Bonilla, I. Chades and A. Dezfouli. Optimizing sequential experimental design with deep reinforcement learning. ICML 2022, PMLR 162:2107–2128. https://proceedings.mlr.press/v162/blau22a.html
- C. Cheng and X. Huan. Optimal stopping for sequential Bayesian experimental design. arXiv:2509.21734v3 (2026).
