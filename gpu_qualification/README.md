# GPU qualification supplement

This record accompanies *Cost-Aware Certificate Completion for Distributed Services*. Start with [RESULTS.md](RESULTS.md): all six settings and all three controls are retained, including the strongest budget-aware marginal control. The primary saving against that control is 1.66%, with matched observed outcomes.

## Reconstruct existing evidence without a GPU

Extract `GPU_Qualification_Record.zip`. From the extracted record root, use Python with NumPy, pandas and SciPy:

```sh
python acquisition_confirmation/audit_results.py
```

This checks frozen source hashes, regenerates all 18 contrasts from raw JSON, independently replays 1,482 stopping decisions and checks sampling, functional outcomes and cost ledgers. It reproduces the original frozen numerical criterion as historical provenance. `RESULTS.md` supplies the later effect-size interpretation; no minimum percentage is imposed for manuscript inclusion. The original protocol and its proposed promotion target are unchanged in `acquisition_confirmation/PROTOCOL.md`.

`acquisition_confirmation/results/batches.jsonl` contains every generated output and test outcome; `checks.jsonl` and `workflows.jsonl` provide every decision and attributed ledger. `data/split.json` identifies development and confirmation prompts. All six cells are dependent views of sixteen independent blocks. Full renewal and model startup are charged to every investigating request. Attribution uses a live common stream, not independently timed standalone jobs.

## Fresh hardware replication

Model revisions and the complete execution environment are in `model_3B.json`, `model_7B.json`, `requirements_frozen.txt` and `hardware_before.txt`. Obtain model weights from their providers under the applicable licenses; weights are not distributed here. EvalPlus 0.3.1 supplies the benchmark data, with dataset hashes in `data/manifest.json`. Provider licenses remain applicable. The 3B model is research licensed; the run is a research evaluation.

A fresh execution requires a compatible GPU, the pinned Python environment, Bubblewrap and the same sandboxed evaluation dependencies. The archived model paths and Bubblewrap bindings reflect the original host; configure equivalent local paths in a separate replication copy. Preserve the original frozen files. Run `prepare.py` to regenerate benchmark splits if necessary, prepare model metadata/weights, then `acquisition_confirmation/prepare_confirmation.py` and `worker.py` in an empty results directory. These scripts reject overwriting a completed confirmation. Any path-adapted replication has new source hashes and must be recorded as a new replication, not the original freeze. Do not disable the code-execution sandbox. Device timings are not expected to reproduce bitwise.

The `development` directory retains the compiled 96-task pilot used to motivate the candidate; it is not algorithmic confirmation. The original runtime and fixture preparation attempts remain under `acquisition_confirmation`. The original server manifest is retained under `provenance` and refers to that earlier snapshot. `SHA256SUMS.json` covers this complete consolidated record.

## Provenance

The study was frozen before its sixteen blocks and completed without outcome-dependent extension. A pre-execution fixture transport repair occurred before model calls. A subsequent exact-JSON analysis repair prevents floating-point parsing from dropping the .35 primary cell. The original versions and repair notes are retained. The effect-size reporting decision was made after completion and does not revise the original protocol or observations.
