# E29 · Knowledge and model depth

We assembled 47 knowledge modules and 20 other modules for a matched depth comparison.<br>
Adding [E31](../e31_breadth/README.md) gives 436,857 examples and 4,900,436 target wires per pass.<br>
Compare all six arms with the same automated panel. Keep the three primary sizes fixed for the long-chat review.

See the [root ledger](../../experiments.md) for design, caveats and results.
The [dataset snapshot](https://github.com/ml-circuits-research/sop-llm-dataset/tree/3eb03548c9fcda4327d4be7c0b1ab8beefcbd774)
includes source identifiers, attribution and per-part checksums. The selection is
English only and contains short encyclopedia leads and common relations.
Context, prompt and output are ordinary SOP Lang Syntax readings from soplang-nlu.
Category keywords and question templates appear only during offline preparation.
The topic labels are approximate, and published sources may contain errors.

[Simple English counts](counts.json) keep 1,078 articles out of the added training
curriculum. A separate dev split rephrases the question for 9,675 training topics.
The [additional modules](extra.json) exclude the normalized Simple titles. The
[knowledge panel](facts_test.py) samples 20 questions from each of nine domains
in each of the two splits. Equality after normalization is strict recall.
An alternative answer is ungraded for factual support. General pretraining may
already include information about any topic. This is a test of an added curriculum.

To rebuild from the pinned CSVs, use the existing E16 vocabulary and the external
data directory. Run commands from the repository root with PYTHONPATH=. and
WIREVM_READER=spacy-direct. No Wikipedia download is needed for this path.

```sh
Y=experiments/e29_facts
CUDA_VISIBLE_DEVICES='' python "$Y/check.py"
CUDA_VISIBLE_DEVICES='' python "$Y/features.py"
CUDA_VISIBLE_DEVICES='' python "$Y/verify.py"
CUDA_VISIBLE_DEVICES='' python "$Y/preflight.py"
bash experiments/e31_breadth/prepare.sh
bash experiments/e31_breadth/mix.sh
bash "$Y/run.sh"
```

[run.sh](run.sh) waits for a successful E28 pair, then starts the combined job
and the evaluations. [learn.py](learn.py) loads cache digests before training.
All models and logs are external. For the raw preparation path, run the E23
extractor on the original Simple English Wikipedia and ConceptNet files, then
pool.py read and dataset.py. Run features.py with the simple modules alone
before expand.py to generate simple-vocab.json, then rebuild features with
the full set. The English source is the first local 20231101.en parquet shard.

For the pre-curriculum controls, run `bash experiments/e29_facts/baseline.sh`
in parallel. This CPU job waits for both E28 checkpoints and uses the same
360 questions, split and normalization. E28 and E29 differ in rehearsal,
output vocabulary and knowledge exposure. A change between them cannot
be attributed to knowledge alone.

Run `python experiments/e29_facts/report.py` to update the measured section
of [experiments.md](../../experiments.md) and [results.json](results.json).
The report validates counts and cross-checks model hashes across panels.

[Development curves](trajectory.py) compare the quantized checkpoints from passes
1, 4 and 8 without using the final panels for selection. Run
`bash experiments/e29_facts/trajectory.sh` after the main job starts. It waits for
each completed receipt. Use the 1,024 E25 calibration dialogues and keep cases where
both the true history and a shifted history can express the same held-out answer.
Context preference counts ties as half. wireVSS perplexity includes field choices
and copy locations per action. It is not BPE perplexity. The point cosine includes
sentence and turn markers. The circuit cosine covers the whole reply. Each measure
is interpretable within its own architecture. Run the angle calibration separately
for each pointVSA checkpoint. These probes never feed labels back into training.

For a descriptive trajectory on the already-used social scripts, run
`CUDA_VISIBLE_DEVICES='' python experiments/e29_facts/social_curve.py`. It generates
whole histories at passes 1 and 4 and scores the 131 designated social turns.
The final panel supplies the same measures for pass 8. This addition was
specified after pass 4, with the training schedule and primary sizes unchanged.

With the primary archives available, run `python experiments/e29_facts/blind.py`
to produce 30 randomized pairs for manual review. It can score only the required histories while the larger panel is running. The A/B order varies by
item. The selection includes ten pairs per architecture comparison. The answer
key stays in external-data. Human ratings do not affect the training run.
