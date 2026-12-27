# When should testing stop? Cost-aware qualification of software service replacements

Koffka Khan · The University of the West Indies, St. Augustine

[Manuscript PDF](manuscript.pdf) · [LaTeX source](manuscript.tex) · [Replication guide](supplement/README.md) · [Highlights](Highlights.txt) · [Author biography](Author_biography.txt)

This research article was prepared for consideration by the *Journal of Systems and Software*. It develops the earlier certificate completion study using new theory, software measurements and CPU experiments. The original evidence remains in the parent repository. The manuscript was reconstructed using those records and the new analyses. It is a working manuscript.

## Choosing a release rule

* For a fixed traffic split with a single risk requirement, first consider direct sampling of that split.
* For separately auditable bounds and a fixed test order, evaluate the best possible remaining prefix.
* If each configuration needs its own bound and the team can reallocate the remaining tests, compute whether any affordable allocation can still pass.

In 300 primary queues, the joint calculation qualified 1,405 of 3,600 candidates, compared with 1,231 under the budget-aware marginal rule. Direct sampling with early stopping qualified more candidates and cost less under its own evidence requirement. The paper also describes a queue in which freed credits displaced a later approval.

## Building the article

From this directory run `pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex` three times with a standard TeX Live installation. References are included. Leave the figures, section files and supplement directories together. The oracle and multiple-mixture subsections are read directly from the supplement. The article can be typeset without executing the experiments.

## Running the study

Follow the [replication guide](supplement/README.md) for dependencies and commands. The primary and secondary experiments use generated requests and controlled service measurements. The earlier simulation, network and code-generation studies are separate [checks of archived records](supplement/legacy/README.md). The experimental results do not establish a production field effect.
