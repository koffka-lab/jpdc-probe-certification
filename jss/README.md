# When should testing stop? Cost-aware qualification of software service replacements

Koffka Khan · The University of the West Indies, St. Augustine

[Manuscript PDF](manuscript.pdf) · [LaTeX source](manuscript.tex) · [Replication guide](supplement/README.md) · [Highlights](Highlights.txt) · [Author biography](Author_biography.txt)

This research article was prepared for consideration by the *Journal of Systems and Software*. It develops the earlier certificate completion study using new theory, software measurements and CPU experiments. The original evidence remains in the parent repository. The manuscript was reconstructed using those records and the new analyses. It is a working manuscript.

## Should a team redirect tests?

With presampled labels available to the stopping rule and a budget of 3,072 billed calls per 16 SQL proposals, switching lost 0.465 true approvals per queue on average. With 6,144 calls, it gained 0.773 at an incremental cost of about 1,600 calls per extra true approval. An exploratory replay without advance labels gave switching the lead at both budgets. At 3,072 it gained 1.215 approvals. The [routing and valuation checks](supplement/decision/README.md#route-and-price-checks) distinguish metered spending from prepaid capacity.

In the WebP study, interleaving saved 219 calls over switching at the main budget. Its small yield gain was sensitive to the mix of configurations. No tested schedule qualified any of 383 eligible WebP proposals near the limit.

[Five policies and shared budgets](supplement/decision/) · [Three WebP builds](supplement/decision/README_codec.md) · [Exact scheduling benchmark](supplement/flexible/) · [Dependence and drift](supplement/stress/)

## Versioned experiments

[SQLite application](supplement/releases/) · [Query plans](supplement/planner/) · [CPython benchmarks](supplement/external/)

When an aggregate check passes, redirecting the remaining calls to unresolved endpoints preserves all approvals of continued direct testing under the same mandatory routing prefix. At 768 calls it added 129 approvals in 2,048 paired SQL replays. The larger cost of unsuccessful investigations increased mean spending overall. The same policy cost less on the two eligible CPython panels at that cap. The paper gives a conditional cost crossover for the SQL layouts and an explicit example showing the boundary of the theorem.

## Choosing a release rule

* For a fixed traffic split with a single risk requirement, first consider direct sampling of that split.
* For separately auditable bounds and a fixed test order, evaluate the best possible remaining prefix.
* If each configuration needs its own bound and the team can reallocate the remaining tests, compute whether any affordable allocation can still pass.

In 300 primary queues, the joint calculation qualified 1,405 of 3,600 candidates, compared with 1,231 under the budget-aware marginal rule. Direct sampling with early stopping qualified more candidates and cost less under its own evidence requirement. The paper also describes a queue in which freed credits displaced a later approval.

## Building the article

From this directory run `pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex` three times with a standard TeX Live installation. References are included. Leave the figures, section files and supplement directories together. The article reads several theory and experimental subsections directly from the supplement. The article can be typeset without executing the experiments.

## Running the study

Follow the [replication guide](supplement/README.md) for dependencies and commands. The studies use generated requests, controlled service measurements, recorded trip data and independent benchmark summaries. The earlier simulation, network and code-generation studies are separate [checks of archived records](supplement/legacy/README.md). The experimental results do not establish a production field effect.
