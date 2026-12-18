# Independent transfer of simulated conversations

Both small models choose every tool and argument freely with the shared executor.
The primary score follows their own world across turns. A second pass restores the correct world before each request.
Only independently reviewed targets count. This panel is for reporting after development selection.

## Inputs

Run from the repository root. The two frozen directories each contain `inputs.json`, `report.json` and `groups.jsonl`. Use the exact training selection from the matched continuation and a separate freeze with `--evaluation` for the reviewed transfer editions. The latter has evaluation purpose, a distinct recipe split, and no training sources. Never add it to training.

The evaluation actor, seed, module, session and private goals must be disjoint from the simulated training cohort. Changing a style instruction alone does not make a new goal. For each evaluation module the checker regenerates [transfer goals](../../simulated_conversation/transfer_goals.py) at the original attempt count and seed. It matches the published objective rows, family and simulated actor to the retained sessions. The generator checks the inventory of withheld values. It records a configuration fingerprint per session. Structural similarity across plans remains possible.

A reviewer supplies a UTF-8 CSV before seeing either policy. Use the full session ID from the published module and the original zero-based turn, including preceding rollbacks in that numbering.

```csv
session,turn,category
000000000000000000000001,2,reference
000000000000000000000001,2,return
000000000000000000000001,3,other
```

Every target needs a tag. Allowed values are `reference`, `correction`, `return`, `multipart`, and `other`. Use one row per applicable tag and reserve `other` for a turn with no specific tag. Labels on known context or skipped turns are permitted. The evaluator never infers categories from text or from the family of a private goal.

## Running

Set `TRAIN`, `PANEL`, `TAGS`, `BASE`, `CANDIDATE`, and `OUT` to paths. Each model path is the folder containing `model.zip` and `training.json`. Pair original and simulated continuations of one architecture. A retained initial checkpoint belongs to the original two-pass fit and is verified against its `selected.json`. Use fresh output directories.

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export WIREVM_READER=rvss R="$(realpath "$DR")/references-round"
export CUDA_VISIBLE_DEVICES='' PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
D=experiments/augmentation/transfer
nice -n 15 python -B -m unittest discover -v -s "$D"
nice -n 15 node --test "$D/restored.test.mjs"

# No policy inference. Review the admission report before final evaluation.
nice -n 15 python -B "$D/evaluate_transfer.py" --train "$TRAIN" --eval "$PANEL" \
  --tags "$TAGS" --out "$OUT/preflight"

# Only after freezing the comparison. Repeat per architecture in a new directory.
nice -n 15 python -B "$D/evaluate_transfer.py" --train "$TRAIN" --eval "$PANEL" \
  --tags "$TAGS" --base "$BASE" --candidate "$CANDIDATE" --out "$OUT/scored"
cmp "$OUT/preflight/admission.json" "$OUT/scored/admission.json"
```

The reference run's typed menu, packed runtime and WASM must be present under `$DR/compare`. Use `--repo PATH` to override `../sop-llm-dataset`. No API client is invoked.

## Reading the results

* `admission.json` binds frozen input hashes, dataset revisions, source manifests, actor IDs, goal fingerprints and CSV hash. Before loading either model, the executor replays each accepted or contextual recipe. Public fingerprints hash the encoder features and pointer types at the first decision on the reference world, using the same rule as curation. Any evaluation target found among simulated training inputs is listed and kept as unscored context. The count of repeated text with different public input is separate. This check concerns simulated augmentation, not the full pretraining corpus.
* `turns.json` saves four strict verdicts per retained request. The [autonomous runner](../../references/runner.mjs) starts each simulation empty and carries the model's own committed world, including context. The [restored pass](restored.mjs) independently reloads the prior reference state through SOP serialization at every turn. Both use [the same strict effect comparison](../../compare/scoring.mjs). Neither gets the current reference action. A skipped rollback leaves the committed clock unchanged. Category joins use the source clock.
* `scores.json` reports counts, successes unique to each side, percentages and paired differences in percentage points. It compares models within each pass and compares the two passes within each model. A multiply tagged turn counts once overall and once in each corresponding group. The 95% percentile intervals resample whole sessions 5,000 times with seed 731, weighting each sampled request equally. A single session gives no interval. Empty groups are null. Intervals cover variation across these sessions only. They cannot establish robustness across training seeds or human speakers.

The restoration gap measures sensitivity to prior state errors on a fixed recorded dialogue. The simulated interlocutor does not adapt to a wrong answer during either replay. The strict scorer can penalize some reasonable alternatives.
