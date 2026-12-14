# E28 · Fixed overnight training plan

We train wireVSS, pointVSA and circuitVSS on the same 153 sources.<br>
circuitVSS finished both passes. Its first pass matches the E19 pretraining checkpoints byte for byte.<br>
Compare three generators after one pass. The second pass stays separate and searchVSS is out of scope.

## Fixed scope

* [Paired](paired.py) starts both predictors from random weights with seed 371.
  Each train example is read and vectorized once for the two networks.
  The [E16 inventory](../e16_transfer/progress.json) has 153 sources,
  1,094,661 examples and 99,397,898 logical wires including 47,755,265 targets.
  Until the final count checks pass these are planned counts. The two predictors
  share each batch and the supervised positions, including at shifted window
  boundaries. The future point is available to the loss only. Its alignment is
  checked against every visible successor. wireVSS uses the factorized loss and
  pointVSA predicts a 2,048-component point. Their losses have different units.
  Snapshots at waves 10, 22 and 39 precede the two shared E25 adaptation stages
  of 189,513 mixed and 73,354 focused examples. decodeNL stays fixed.
* [Circuits](circuits.py) uses E19's direct 8,192-component configuration, seed
  and complete response caches. Two passes through the same 153 sources give
  198,795,796 planned logical wire exposures, counting repetitions. Whole turns
  have their own supervision convention for system messages. The E19 mixed and
  focused adaptation stages follow. Compare against E19 direct after one pass.
* searchVSS was stopped by request after 28 shards and 709,029 pairs.
  Its checkpoint remains available. It has no role in training or scoring the three generators.

The corpus consists of existing formalizations. No new web data, labels, user
logs or automatic tuning are involved. The data plan excludes E27 scenes.
All jobs use the same GPU. Wall times overlap. A 9-hour timeout applies to
each invocation. No retries or automatic publication. On the next review,
check completion, actual wire counts and losses before looking at anonymous
dialogue pairs. Keep the four-way choice test separate from generated replies.

## Local execution

Run each command once in its own persistent shell with the Spark environment
active, from the repository root. Each invocation has an exclusive lock and
uses the latest saved stage if manually restarted. The paired run requires
E16 and E18 batches, the circuit run uses E19 d8192. The old E17 points cache is unnecessary.

```sh
bash experiments/e28_scale/launch.sh circuits
bash experiments/e28_scale/launch.sh paired
```

Under ../external-data/wirevm/e28, inspect each job's .status and .log.
A status of running means the wrapper has started. Verify the process is alive.
Zero means normal exit. Progress files are paired/progress.json,
and e28-double/train.json. Paired loss fields contain
sums over steps. Model archives are under paired and
../external-data/wirevm/models/e19/e28-double. Keep resume files until review.
