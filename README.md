# Scalable certification acquisition for distributed participation

Koffka Khan, The University of the West Indies, St. Augustine. Reproducibility release **v1.2.0-jpdc**.

This public supplement contains code, protocols and acquired evidence. The manuscript and editorial documents are delivered separately. Earlier experiments and unfavorable outcomes are preserved in prior releases.

## Scalable search and MDP study

The new source solver applies classical Dinkelbach fractional programming to the separable finite-grid acquisition score. It uses O(Cm) work and storage per iteration rather than materializing m**C sources. It is numerically checked against exhaustive finite products and benchmarked through 2048 contexts. This is not a new fractional-programming principle or a continuous-global-optimality result.

The acquisition problem is formulated as a count-state MDP. The implemented fitted-model receding-horizon policy compares variance and deficit continuations with paired Monte Carlo rollouts. Frequentist confidence sequences and actual economic gates independently authorize replacements. No claim of an optimal MDP solution is made.

The sources and protocol were [frozen publicly before confirmation](https://github.com/koffka-lab/jpdc-probe-certification/commit/7dee762b7c9df2916cdb70c1c04d9dc62cfa7cca). The campaign contains **5280 workflows** across 2, 8, 32 and 128 contexts, three horizons and three generating laws. All actual controller elapsed time, including search and rollout, is charged. Historical acquisition and failed investigation remain in total costs. Validation replays all workflows and 73800 checkpoints. The study uses synthetic observation laws and measured controller computation; it is not a 128-context physical distributed deployment.

A separately frozen [author-requested timing extension](https://github.com/koffka-lab/jpdc-probe-certification/commit/d3ca1022089f97a7a3a22134b85c6b143e293aee) adds 2048 contexts after the original confirmation. Median score construction plus search is 2.717 ms across 30 states and four configurations; at most four fractional iterations are observed. This extends search timing, not full acquisition outcomes.

### Findings

- At the favorable 960000-round remaining horizon, scalable variance probe and plausible-direct methods both replace on all 60 paired blocks at every context count. At 128 contexts, additional cost including computation is 52050.0 versus 92187.7 units: a 43.5% reduction. The adjusted paired total-cost interval is [-42329.9, -37945.4] units. This is approximately 0.85% of direct lifecycle cost and 6.86% savings versus immediate reactive, including historical expenditure.
- A 60/60 primary cell has simultaneous one-sided lower replacement probability 0.90497 under the prespecified 20-cell adjustment. Lower bounds below 0.90 indicate insufficient evidence for the requirement, not proven unreliability.
- The fitted MDP does not improve the favorable primary decision. Probe-MDP replacement falls to 53/60 at 128 contexts; the equivalent variance method achieves 60/60. MDP stopping reduces unsuccessful heterogeneous investigation by approximately 80.4% at that dimension and longest horizon, but both methods still lose money relative to immediate reactive. The MDP is retained as an evaluated extension, not advertised as a superior default.
- Short horizons and early evidence expiry can erase gains. No environmental-population generalization follows from fresh seeds under development-selected laws. No conditional risk certificate guarantees realized repayment or field transfer.
- Earlier controlled TCP findings retain their single-host, two-context scope and nominal reliability interpretation. The new scaling study addresses the source-search bottleneck rather than adding GPU experiments.

## Reproduce this release independently

Download `JPDC_Scaling_MDP_Update.zip` and `SHA256SUMS.txt` from [v1.2.0-jpdc](https://github.com/koffka-lab/jpdc-probe-certification/releases/tag/v1.2.0-jpdc). Verify the archive checksum and extract it. Its root is `JPDC_Supplement/`. Install the numerical dependencies in `SCALING_REQUIREMENTS.txt` if needed, then from that root run:

```bash
python3 reproduce_scaling.py --mode analysis --destination /absolute/empty/replay
```

Analysis replays stored observations, gates and accounting and regenerates aggregate CSVs and the figure. It preserves recorded computation measurements rather than pretending that timing can be reproduced bit-for-bit. `--mode full` acquires fresh realizations at the same frozen seeds, then runs a new timing benchmark. It requires Linux CPU affinity for logical CPUs 0--8. Full execution preserves the original evidence by requiring an empty destination. Host-dependent timing can change economic decisions. The default risk/cost laws and optional budget are fully specified in `SCALING_PROTOCOL.md`.

`results/scaling/confirmation/` contains every raw workflow; `results/scaling/development*` contains all acquired development records. Earlier Bayesian and sparse fitted-rollout source versions are retained as `code/scalable_acquisition_development_v*.py`. These are failed/development designs, not additional independent confirmation. `results/scaling/analysis/` contains complete summaries, terminal reasons, primary paired contrasts and validation reports. The source search uses 21 grid points per coordinate; exhaustive timing above four contexts is deliberately not attempted.

## Earlier studies and complete archive

To reproduce the earlier manuscript studies, also download the two base archives from [v1.0.0-jpdc](https://github.com/koffka-lab/jpdc-probe-certification/releases/tag/v1.0.0-jpdc) and `JPDC_Revision2_Update.zip` from [v1.1.1-jpdc](https://github.com/koffka-lab/jpdc-probe-certification/releases/tag/v1.1.1-jpdc). Extract base, revision2 and scaling updates in that order into one directory. `COMBINED_FILE_SHA256SUMS_v1.2.0.txt` verifies the resulting combined tree; `SCALING_FILE_SHA256SUMS.txt` verifies this standalone scaling update. Prior manifests describe prior snapshots, including their prior README files.

From the combined directory, `python3 reproduce_revision2.py --mode analysis --destination /absolute/another/empty/replay --physical` replays the retained simulator and physical study. Earlier code and protocols remain unchanged. The earlier controlled physical benchmark uses actual nine-worker TCP/HAR execution and retains all failures, but does not validate a production reliability guarantee or a long-lived physical deployment.

## Mathematical positioning and attribution

The confidence sequences, finite-grid fractional optimizer and MDP experimental-design formulation use established mathematical foundations. The contribution is the implemented certification-acquisition procedure, measured scaling and experimentally documented limits. See Dinkelbach (1967), doi:10.1287/mnsc.13.7.492; Blau et al. (ICML 2022), https://proceedings.mlr.press/v162/blau22a.html; and Cheng and Huan, arXiv:2509.21734v3. The work does not establish a new general mathematical theory.

Original benchmark attribution remains in the base archive's `DATA_ATTRIBUTION.md`; this repository grants no additional rights to third-party data. Contact: koffka.khan@sta.uwi.edu.
