# CPU round trips with three WebP builds

[PLAN.md](PLAN.md) fixes the corpus split, three endpoint scales, reference build, qualities, thresholds and contract. The observations are per-image squared errors. No deployment traffic, user judgments or latency measurements enter this experiment.

## Reproduction

From this directory, run `python3 -B audit_codec.py` for the offline check using NumPy. It checks nearest ranks, recomputes 689,472 configuration flags from the score files by scalar comparisons, tests the contract with rational arithmetic and compares all four CSV files. Use `--save` to regenerate those tables. Their decimal columns use 12 significant digits. Printed values never determine eligibility.

Run `python3 -B measure.py --check` for a live CPU replay in a temporary directory. It compares all raw calibration scores, thresholds, test scores, labels, settings, data types and provenance against this archive. A separate collection can be written to a new directory with `python3 -B measure.py --out NEW_DIRECTORY`. Both commands also accept `--libraries PATH_061 PATH_150 PATH_160` for three trusted local libraries in that order. No files are downloaded.

The live replay used Linux x86-64, AMD EPYC 9V74, CPython 3.12, NumPy 2.3.5, scikit-learn 1.8.0 and the following shared libraries. The script verifies SHA-256 before loading and queries both encoder and decoder versions. The file names below identify the study environment. The library hashes in [calibration.json](calibration.json) are needed for exact reproduction. Build settings and hardware can affect results.

| libwebp | Source in the study environment | Library |
|---|---|---|
| 0.6.1 | cadquery-ocp 7.8.1.1.post1 | cadquery_ocp.libs/libwebp-702eed9c.so.6.0.2 |
| 1.5.0 | System library | /usr/lib/x86_64-linux-gnu/libwebp.so.7.1.10 |
| 1.6.0 | Pillow 13.0.0 | pillow.libs/libwebp-51b0b3f7.so.7.2.0 |

## Measurement and files

The corpus comes from E. Alpaydin and C. Kaynak, [Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49), UCI Machine Learning Repository (1998), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The tables supply derived measurements. The original images remain in the upstream distribution.

Take the 1,797 images from `sklearn.datasets.load_digits().images` in source order. The corpus hash uses the unsigned byte intensities in row-major order before transformation. Round each level to the nearest integer after multiplication by 255/16, duplicate it in all three channels and repeat each pixel into a square of side 2, 4 or 8. The resulting images are 16, 32 or 64 pixels on each side. Call `WebPEncodeRGB` then `WebPDecodeRGB` on the same build. Sum squared integer differences across RGB channels and pixels. Both buffers are freed by the originating library.

* `calibration.npz` contains integer squared-error sums (`sse`) for endpoints A, B and C on the first 600 images at quality 40 using 1.5.0. The code wrote the calibration arrays and JSON before evaluating the remaining inputs. The ranks 540, 492 and 462 gave limits 24,340, 210,225 and 35,174. The different limits reflect separate calibrations on different image sizes.
* `scores.npz` contains `sse` with axes build, quality (25, 40, 50, 65), endpoint and remaining image in source order. Its shape is (3, 4, 3, 1197). Codes −1 and −2 denote failed encoding and failed decoding or dimension mismatch. No such errors occurred. A score fails if negative or strictly greater than its endpoint limit. Each of the 43,092 test round trips was measured once per collection. Settings that share an endpoint quality reuse those observations.
* `profiles.npz` holds the binary array `fail` on axes (192 settings, 3 endpoints, 1197 inputs). The integer array `settings` lists the zero-based build index and three quality values in lexicographic order with C varying fastest. No settings were discarded.
* `codec_cells.csv` gives errors, ties, excesses and failures for each measured build, quality and endpoint. `codec_settings.csv` gives configuration identifiers, identical-profile groups, multiplicities, counts, risks, violations and eligibility. A profile is the complete ordered binary array for one configuration. Its identifier follows first appearance. The signed margin is the largest of the pooled risk minus 0.15 and the three local risks minus 0.25. The pooled weights are 0.60, 0.30 and 0.10. A margin at most zero qualifies the configuration in the finite population. Absolute margins at most 0.025 count as near.
* `codec_summary.csv` reports profile and configuration totals separately. `codec_contrasts.csv` pairs builds at fixed qualities and pairs adjacent qualities of one endpoint with the build and the other qualities fixed. Its score and flag comparisons count each matched input once per affected cell. Its configuration comparisons count all setting pairs, including repeated profiles.

## Interpretation

Among 192 configurations, 72 meet all four constraints. The 96 distinct binary profiles include 30 eligible profiles. The queue experiment draws configurations uniformly, so repeated profiles receive their actual multiplicity. The pooled requirement alone would allow 30 configurations with a local violation.

The 1.5.0 and 1.6.0 builds produced identical scores on all 14,364 matched test round trips. Comparing 0.6.1 with 1.5.0 at fixed inputs and qualities changed 4,746 scores and 328 flags. At quality 40 on endpoint C the failure count fell from 320 to 298 out of 1,197. This moved nine settings across the local limit, all with A and B qualities at least 40. These nine settings on each of the three builds account for all 27 near cases. At fixed build 1.5.0, changing C alone from quality 25 to 40 also moved nine of 16 pairs into eligibility. Changing A from 50 to 65 changed every measured score on that endpoint but left every flag unchanged. The design identifies build and setting contrasts on this corpus. It cannot isolate source-code changes from build effects or estimate behavior across future software releases.
