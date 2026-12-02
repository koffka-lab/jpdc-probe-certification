# Frozen GPU acquisition comparison

## Purpose and decision

Test whether joint completion screening reduces the measured work of an independently commissioned qualification request, compared with guarded stopping and pure marginal stopping. Compiled Qwen2.5-Coder-7B-Instruct is the baseline and compiled 3B is the candidate. The fixed replacement routes half of independent requests to each model. This study certifies benchmark-specific functional risk, not software correctness in general.

The allowance is a hard number of optional model invocations, in batches of eight. Actual execution time is charged. The stopping theorem is a completion-count result; measured mean runtime is never substituted as a deterministic positive GPU-time bound. No expected-cost repayment guarantee or universal reason to initiate qualification is asserted.

## Frozen panel and sampling

Six requests per independent block: risk limits 0.25, 0.35 and 0.45 crossed with optional allowances of 64 and 256 calls. These are experimental service requirements, not estimates of field prevalence. The baseline is renewed with 128 calls and must have a risk upper bound at most 0.55 before investigation. Failure to renew is retained and charged. The target may require a stricter guarantee than the fallback.

The prespecified primary request is risk limit 0.35 with 256 optional calls. This was selected using the development-only design check, which suggested a joint uncertainty obstruction and room for an incremental effect over a strengthened marginal screen. The other five requests are mandatory secondary results, including the less demanding requirement that can produce replacements. Primary savings and replacement preservation in other cells must be reported separately.

Run 16 fresh paired blocks, seeds 420260001 through 420260016. No early success stopping or outcome-dependent extension. A three-hour process watchdog is an operational limit, not a statistical endpoint; an interrupted incomplete study cannot pass. The 96 development tasks are excluded. For each source observation, sample the benchmark with probability one half, then sample uniformly with replacement from its reserved tasks (116 HumanEval+, 330 MBPP+). Fresh batch decoding seeds are independent of task selection. The estimand is conditional on this fixed benchmark population. Repeated prompts are not new independent tasks or evidence of generalization to an unknown task population.

## Serving and common evidence

BF16, compiled SDPA, serving batch size four (two batches per eight-call decision interval), fixed left padding to 1,024 input tokens, maximum 768 new tokens, temperature 0.2 and top-p 0.95. An input exceeding the declared 1,024-token service limit is retained as a functional failure. All methods receive this identical serving configuration. Fixed batch shape and independent row-wise sampling define the source law. Generation, CPU tests, and GPU sharing conditions are recorded.

The study executes a live common evidence stream. All methods use the same variance-per-measured-cost source allocator and receive identical observations until they stop. A source batch is physically generated and tested once; every active workflow is charged its full measured batch cost. Evidence generated after a workflow stops is not available to that workflow. This isolates stopping and avoids counting cached outcomes as fresh physical audits. The study's actual total expenditure and each workflow's attributed stopped-prefix expenditure are reported separately. Attributed time is not a separately measured standalone-job elapsed time.

Requests within a block share the renewed baseline and source trajectory. In the full-renewal account, each request is charged the complete baseline cost. Inference is paired at the independent block level, never treating the six requests as independent replications. Full model loading and compilation/warmup expenditure is charged to each investigating workflow in the conservative primary account; session-amortized and evidence-reuse views are secondary. Test-fixture preparation is a measured campaign setup cost allocated equally across blocks, with full-setup sensitivity also reported. All failed investigations and controller work are charged.

## Controllers and statistical protection

All workflows use the same two-source Jeffreys-mixture time-uniform confidence sequences, with total risk error 0.02 allocated equally to the two sources. Running intersections are retained. The fixed mixture is certified only if its weighted risk upper bound meets the requested limit and the intersections are nonempty. Check certification, invalid intersection, target exclusion and budget exhaustion before additional screening, and check again after the last permitted batch.

Guarded stopping requires at least 32 observations from each source and an estimated mixture risk more than 0.01 above the requested limit. Pure priced-marginal stopping sums independently necessary source counts using retained lower bounds. Because call credits have deterministic unit price, no unnecessary exponential-cost penalty is imposed. Joint stopping retains the coupled mixture constraint and solves the two-source integer completion problem exactly. A fourth, stronger budget-aware marginal control gives each other source the entire remaining allowance when deriving necessary marginal counts. This is a prespecified stress test against a stronger simple control.

Completion screens use an optimistic all-zero extension of the same certificate. The joint screen can stop only if even the optimistic joint completion needs more calls than remain. Tests compare the search with exhaustive integer enumeration. Preservation concerns completion of this specified certificate under this allocation and allowance; it is not optimality over all possible sequential tests.

## Functional outcomes and success criteria

After acquisition, draw 32 independent service requests per block using a separate seed stream. Execute both models on the same requests and retain a common independent routing coin for the fixed half/half policy. Score each method's returned policy on these common outcomes; baseline retention uses the 7B output. This measures functional outcomes under the benchmark service law. It does not establish unrestricted software correctness or a production noninferiority guarantee.

The primary acquisition comparison uses full-renewal, full-startup charged elapsed work, including generation, parallel CPU testing and controller overhead. Report GPU-event generation intervals separately. Against each of the three investigating controls, report the paired mean cost difference and a two-sided t interval with familywise 0.05 Bonferroni adjustment across three comparisons. Report ratio-of-means savings with paired block-bootstrap intervals as descriptive supporting estimates.

Promotion requires a point saving of at least 5% and at least 10 charged seconds per primary request against all three controls, adjusted cost-difference intervals below zero, no observed replacement losses against any control across the full panel, and no contradiction of the completion-preservation check. This does not imply the lower confidence bound on percentage savings exceeds 5%. Outcome discordances, returned-service correctness and baseline-admission failures remain visible. Sixteen blocks cannot establish a 0.90 or 0.95 population replacement-success requirement; no such claim will be made.

Regardless of outcome, retain the entire frozen comparison separately from the manuscript. No favorable-cell substitution, removal of the strengthened control or reselection on confirmation outcomes is permitted.
