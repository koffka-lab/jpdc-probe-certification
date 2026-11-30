# JPDC certification-acquisition supplement

**Probing Beyond Deployable Policies: Acquisition-Efficient Certification for Distributed Participation**  
Koffka Khan, The University of the West Indies, St. Augustine.  
Version: **v1.0.0-jpdc**, 30 November 2026.

This public repository contains the research supplement. The manuscript and journal submission documents are supplied separately.

## Download the reproducibility evidence

Open [Releases](https://github.com/koffka-lab/jpdc-probe-certification/releases) and select **v1.0.0-jpdc**. Download `JPDC_Supplement.zip`, `JPDC_Prepared_Data.zip`, and `SHA256SUMS.txt`. The first archive contains code, protocols, raw results, numerical tables and validation; the second contains the prepared public benchmark inputs and provenance. Extract both ZIP files into the same fresh directory. Both use `JPDC_Supplement/` as their root. `SHA256SUMS.txt` checks the two downloaded archives, and `JPDC_Supplement/FILE_SHA256SUMS.txt` checks all reconstructed files.

The full archives retain unsuccessful development routes, historical experiments, fresh confirmation, nominal physical measurements and the Reno–BBR panel. No failed contracts were removed. Historical paper drafts, editorial correspondence and internal assessment notes are not part of the public supplement.

## Reproduce the current analyses

Use Python with NumPy, SciPy, pandas and Matplotlib. The frozen environment is recorded in `PROBE_ENVIRONMENT.json`. From the extracted `JPDC_Supplement` directory:

```bash
python3 reproduce_probe.py --mode analysis --destination /absolute/new/output
```

For fresh simulator confirmation:

```bash
python3 reproduce_probe.py --mode full --destination /absolute/new/output
```

Add `--physical` or `--tcp-variants` only when the benchmark companion, multiprocessing and loopback networking are available. The TCP panel requires kernel support for Reno and BBR. Run physical benchmarks without competing jobs. Their actual timings can differ across machines. The acquisition rule charges measured controller computation; sufficiently different timing can therefore change stopping decisions.

The source snapshot in this repository exposes the code, protocols and selected summary/validation files for inspection. The release archives contain the full acquired observations needed for numerical replay. Generated LaTeX table fragments are supplied to the analysis scripts; the manuscript itself is distributed separately.

## Main findings and boundaries

- Four primary contrasts were frozen before confirmation. End-to-end confirmation uses 60 standing-evidence and 60 cold-start seed blocks; context/horizon endpoints are not independent new contracts.
- All five methods certify the same 20% replacement on 120 matched contracts. Probes reduce additional nominal audit waiting by 52.7% against adaptive plausible direct auditing; the fully charged lifecycle reduction is 0.64%.
- The variance allocator matches the main probe results. Cold-start gains are small. At the demanding 25% target, probe succeeds on only 8/120 contracts and no workflow satisfies the target-success requirement.
- A posterior diagnostic identifies a baseline-uncertainty certificate ceiling in 27/120 initial records at the 25% target, remaining in 15 final probe runs. This is an oracle explanation of existing traces, not another independent confirmation or a controller input.
- The Reno–BBR factorial contains 19,200 actual rounds across four seed blocks, two payloads and two buffer settings. It is single-host sensitivity evidence, not a WAN congestion benchmark or production reliability guarantee.
- The mathematical components use established confidence sequences, sequential information bounds and cost-optimal allocation. The contribution is the protected acquisition architecture and its bounded operating evidence, not universal algorithmic superiority or new general probability theory.

## Data and attribution

`DATA_ATTRIBUTION.md` identifies the original public datasets and their terms. Source manifests and preparation hashes are included. Original providers retain their rights; public availability of this supplement does not replace their license terms. No additional license for third-party data is granted here.

Questions: koffka.khan@sta.uwi.edu. Please cite the associated manuscript title and this release when using the material.
