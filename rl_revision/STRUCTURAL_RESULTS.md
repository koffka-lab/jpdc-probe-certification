# Certificate completion obstruction

Let U_eta(n,k) be the upper endpoint of the Jeffreys beta-binomial confidence set, with U(0,0)=1 and eta<1/2. Let current running bounds on action i in context c be [l_ci,u_ci], and weights v_0=1-a and v_1=a in (0,1). The target is fixed. Set t_ci=(epsilon-v_(1-i) l_c,(1-i))/v_i.

Define d_ci=0 when u_ci<=t_ci; otherwise d_ci is the smallest nonnegative integer m with U_eta(n_ci+m,k_ci)<=t_ci (infinite if no such m exists). Values may be safely truncated at remaining integer budget+1. D=sum d_ci.

**Completion obstruction.** On the joint confidence event, every future continuation that passes this shared-cell target gate must acquire at least d_ci new observations from each cell, hence at least D total observations. If every observation costs at least one nominal unit, no continuation can pass the budget and repayment gates when D>B-S or S+K+D>L*g_U. Here B is the nominal optional cap, S is optional expenditure so far, K is measured processing already charged, and g_U is the current upper bound on mean saving. This holds across future adaptive source choices, not only under variance allocation. It is specific to this rectangular gate and fixed target; an additional direct-target test can bypass it and must not be screened using this bound.

**Proof.** The raw upper endpoint is nondecreasing in failures k and nonincreasing in n at fixed k. Therefore any sequence with m new observations has running upper endpoint at least min(u_ci,U_eta(n_ci+m,k_ci)), even if intermediate confidence sets are intersected. On simultaneous coverage the other action's future upper endpoint is at least its current lower endpoint. Passing the mixture gate implies each future upper endpoint is at most t_ci. This forces m>=d_ci. Summing observation costs gives D. A future lower gain endpoint is at most the current upper gain endpoint on simultaneous coverage. The two inequalities then exclude all budget-feasible or repayment-qualified continuations.

For completeness, monotonicity follows directly from successive likelihood ratios. Writing M_nk(x) for the mixture likelihood ratio, M_n,k+1(x)/M_nk(x)=[(k+1/2)/(n-k-1/2)](1-x)/x. At x=(k+1/2)/n the maximized Bernoulli likelihood ratio is at most 2, so the upper root at threshold 1/eta>2 lies to its right. Comparing roots gives monotonicity in k. Also M_(n+1),k(x)/M_nk(x)=(n-k+1/2)/[(n+1)(1-x)], which is at least one at the preceding upper root; this gives monotonicity in n. Boundary cases k=0, k=n and n=0 follow by continuity or the endpoint convention.

This refines the existing sunk-cost futility check by accounting for still-unavoidable evidence. It spends no additional statistical error allowance. It does not promise replacement success for a learned stopping rule. The structural screen can be conservative, and its processing cost must be charged. There is no computation-inclusive dominance theorem.

# Exact cold-probe evidence floor

Consider known baseline risk b, identical fixed target weight a, and zero initial cheap-action observations in each of C independently certified contexts. Put theta=[epsilon-(1-a)b]/a in (0,1), eta=alpha/(3C), and

n_star=min{n>=0: Gamma(n+1/2)/(sqrt(pi) Gamma(n+1)) * (1-theta)^(-n) >= 1/eta}.

Even an all-zero-failure record needs n_star cheap-action observations in every context. Any passing shared-cell certificate therefore requires at least C*n_star cheap-action observations. This count floor is attained by the all-zero-failure record for the risk-only certificate with known baseline. It does not assert a likely sample size when the true cheap-action risk is positive, or sufficiency for repayment.

For fixed alpha and theta as C grows, Stirling's formula gives

n_star = [log C + (1/2) log log C + O(1)] / [-log(1-theta)].

Thus this independently allocated beta-mixture certificate has a sharp best-case C log C cold-probe evidence floor even when source search itself is linear per iteration. With saving bounded by g_max and optional cap rho L, a necessary lifetime condition is L >= C*n_star/min(rho,g_max). This is a certificate-specific structural result, not a minimax lower bound over all inference methods or a new general confidence-sequence theorem. Existing historical cheap-action evidence, structural pooling across contexts, or alternative certificates alter the premise.
