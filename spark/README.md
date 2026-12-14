# Chat experiments on the DGX Spark

We measured data preparation and GPU training on the DGX Spark.<br>
The [cache check](../experiments/e17_review/cache-parity.json) reproduced all tested VSA inputs and targets at batch sizes 20 and 48.<br>
Prepare and verify the remaining modules before resuming the saved optimizer with larger batches.

Start with the [review, results and next gates](../docs/specs/DS/DS34-chat.md). The end goal is planning
and calling site tools. First demonstrate dialogue from predicted points, including follow-ups.

## Setup

Run from the checkout on the Spark. Use a Python 3 environment with NumPy, PyArrow and CUDA PyTorch.
Use Node 22.15+, a checkout of soplang-nlu with the release ZIPs and soplang-words-lib for engine tests.
The spaCy worker needs spaCy 3.8.16 and en_core_web_lg 3.8.0. It can use a separate Python environment.

```sh
export SOPLANG_NLU_ROOT=../soplang-nlu SOPWORLD_ROOT=../soplang-words-lib
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.
python3 -m unittest discover -s tests -p 'test_*.py'
npm ci && npm test
(cd "$SOPLANG_NLU_ROOT" && npm run models:check)
python3 -c 'import torch; print(torch.cuda.is_available())'
export SOP_NLU_SYNTAX_PYTHON="$HOME/spacy-venv/bin/python"  # or your spaCy Python
export SOP_NLU_SYNTAX_MODEL=en_core_web_lg WIREVM_READER=spacy-direct
```

## Current default

`spark/run.sh base` trains field models on the committed CSVs. `spark/run.sh eval` runs the
four-choice comparison, free dialogue, composition tests and isolated ZIP checks. `spark/run.sh all` also downloads
the pinned raw data and rebuilds the CSVs first. Use the commands below for separate comparisons.

The default `fields` run builds from the three spacy-v1 datasets, with D = 2,048 per wire or
4,096 per circuit. Both use width 512. It packages literal atoms and reconstructs held-out wires
from slots. The training membership flags in the external model folder are evaluation inputs only.
Run individual stages from the repository root with the environment above.

```sh
export RUN=fields
spark/train-chat.sh all
spark/train-chat.sh free
spark/train-chat.sh recovery
spark/check-composition.sh
python3 experiments/e9_text/interference.py --models ../external-data/wirevm/models/fields > experiments/e9_text/fields/interference.json
unset RUN
```

`recovery` writes membership, composition, single-pass and repeated-key reports. The package check
loads each distribution in a separate folder, generates replies, then measures their novelty.
Results are in [fields](../experiments/e9_text/fields). For the original run decodeNL was reused
from the same SODA training run. The commands above train it from the same inputs and seed.

## Reproduce the offset baseline

The committed CSVs suffice for training. Only rebuild them when verifying the data pipeline. A rebuild
replaces the named domain, so use a new VERSION for changed readings. The default data step fetches pinned
source files and uses the first 20000, 2000 and 2000 items. The extra inventory step downloads the remaining
SmolTalk shards for counting.

```sh
spark/fetch-chat.sh inventory
JOBS=16 spark/chat-data.sh
RUN=spacy-v1 spark/train-chat.sh all  # decodeNL, wireVSS, circuitVSS, text control, searchVSS
E=experiments/e9_text
M=../external-data/wirevm/models/spacy-v1
for s in wireVSS circuitVSS searchVSS; do
  python3 "$E/free.py" --models "$M" --strategy "$s" > "$E/spacy-v1/free-$s.json"
done
python3 "$E/free.py" --models "$M" --ask "My name is Ana." --ask "What is my name?"
python3 "$E/audit.py" > "$E/audit.json"
python3 "$E/validate.py" | node "$E/validate.mjs" > "$E/native-validation.json"
python3 "$E/controls.py" > "$E/controls.json"
python3 "$E/scale.py" > "$E/spacy-v1/scale.json"
python3 "$E/readers.py" ../external-data/wirevm/soda.jsonl > "$E/readers.json"
python3 "$E/quality.py" > "$E/quality.json"  # needs ../webmeet-dataset, revision aa5035690b
python3 "$E/disagreements.py" > "$E/disagreements.json"
```

The free probe rebuilds points from the training-only dictionary ZIP on startup. If that
file is absent, it reads the training CSVs. The first call can take a minute. `wirevm.chat --ask` is the older, restricted reply selection probe. Use `free.py` for generation.
The JSON files in experiments contain measurements. Data live in [dataset/](../dataset/README.md).

## Isolate representation, decoder and prediction

Run after the spacy-v1 models above. The following runs share the dictionary and decodeNL.
Use the reader environment from Setup. Choose a fresh output directory for new experiments.

```sh
E=experiments/e9_text
python3 "$E/refs.py" > "$E/linked/refs.json"
python3 "$E/aliases.py" > "$E/aliases.json"
python3 "$E/dimensions.py" > "$E/dimensions.json"
for run in linked linked-2048 ordered; do
  RUN=$run spark/train-chat.sh all
  RUN=$run spark/train-chat.sh free
  python3 "$E/recovery.py" --models "../external-data/wirevm/models/$run" > "$E/$run/recovery.json"
done
```

`linked` binds the declared role and adds reachable neighbors. `linked-2048` changes the point dimension.
`ordered` repeats the 512 run with a separate binding for the exact value at each slot position.
The run times include encoding and packing. Contention from concurrent jobs makes them unsuitable for
a speed comparison. For another dimension, use `python3 -m wirevm.vss --width 512 --dim 4096 --layers 7`
with the same data, mode and output flags as in `train-chat.sh`. Check available memory first.
The current trainer materializes all vectors in RAM.

## Reproduce the earlier rVSS pilot

```sh
export WIREVM_READER=rvss
D=../external-data/wirevm
E=experiments/e9_text
DATA=soda-pilot,smoltalk-pilot,stories-pilot
spark/chat-data.sh
python3 -m wirevm.decode_nl --data soda-pilot --out "$D/models/decodeNL.zip" > "$E/decodeNL.json"
python3 -m wirevm.vss --offset-only --data "$DATA" --out "$D/models" > "$E/vss.json"
python3 -m wirevm.chat --models "$D/models" --jobs 12 > "$E/search.json"
python3 -m wirevm.wirelm train --data "$DATA" --tasks dialogue,document --size small --epochs 3 --out "$D/models/tokens.zip"
python3 "$E/tokens.py" "$D/models/tokens.zip" > "$E/tokens.json"
```

The previous token-only and GSM8K commands remain in `run-token.sh` for historical comparisons.
Tool training, a browser release and replacement of the demo wait for the dialogue test.

## Package a prototype

The wireVSS bundle also serves searchVSS. Unpack a bundle in an empty folder and pass that folder
as `--models` to `free.py`. The reader environment above is still needed.

```sh
M=../external-data/wirevm/models/fields
for mode in wireVSS circuitVSS; do
  python3 spark/package-chat.py --models "$M" --strategy "$mode" --out "$M/chat-$mode.zip" > "experiments/e9_text/fields/package-$mode.json"
done
```

## E10 assistant

[Design and results](../docs/specs/DS/DS35-assistant.md). Run from the repository root after Setup.
The measured system used PyTorch 2.14.0+cu130, NumPy 2.5.3, PyArrow 26.0.1, Transformers 4.57.6 and
Tokenizers 0.22.2. To train the semantic variants, point `WIREVM_SENTENCE_ENCODER` to a local snapshot
of sentence-transformers/all-MiniLM-L6-v2 at `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`.
The export includes the tokenizer and frozen weights. Inference loads them from the bundle.
The reader uses the setup variables above. Training uses the committed CSVs. To regenerate those
from raw sources run `spark/fetch-chat.sh inventory` and `spark/assistant.sh input` first.
These commands replace experimental outputs. Preserve previous runs before repeating an experiment.

```sh
D=${WIREVM_DATA:-../external-data/wirevm}
E=experiments/e10_chat
python3 experiments/e9_text/audit.py > "$E/audit-data.json"
python3 experiments/e9_text/validate.py | node experiments/e9_text/validate.mjs > "$E/validation.json"
python3 "$E/overlap.py" > "$E/overlap.json"
python3 "$E/claims.py"
python3 "$E/open.py"   # regenerates the independent transfer prompts
for run in first summary meaning fit expanded scope copy context follow; do
  spark/assistant.sh "$run" all
done
```

The phase argument can also be `train` or `eval`. Summary and meaning use the decoder and
feature export of first. Fit, expanded, scope and copy start at meaning. Context starts at copy.
Follow starts at context. The directory names are in [assistant.sh](assistant.sh). To reproduce
`fit40` and `expanded1`, snapshot the model directory and training report at epochs 40 and 1 of
the full runs. Shortening the schedule changes the learning rate. Run `factors.py` and `recall.py`
on the fit snapshot with `--data everyday-spacy-v1 --models <directory>`. Run `dialogue.py` with
and without `--suite experiments/e10_chat/transfer.csv` on the expanded snapshot. Use `audit.py`
on each output. Check the epoch in the saved report.

```sh
specialist=dialogue-memory,dialogue-service,dialogue-writing,dialogue-social,dialogue-website,dialogue-limits
extra=$specialist,dialogue-context,dialogue-current
python3 "$E/probe.py" --models "$D/models/assistant-site" --out "$E/smooth" --data "$specialist"
python3 -m wirevm.anchors --models "$D/models/assistant-site" --out "$D/models/assistant-smooth" --data "$specialist"
python3 -m wirevm.anchors --models "$D/models/assistant-copy" --out "$D/models/assistant-anchor" --data "$specialist"
python3 -m wirevm.anchors --models "$D/models/assistant-context" --out "$D/models/assistant-blend" --data "$extra"
python3 -m wirevm.anchors --models "$D/models/assistant-follow" --out "$D/models/assistant-thread" --data "$extra,dialogue-follow"
for name in anchor blend thread follow; do spark/panels.sh "$name" "assistant-$name"; done
spark/panels.sh smooth-compact assistant-smooth
python3 "$E/context_probe.py" > "$E/context-probe.json"
python3 "$E/inspect_dialogue.py" "$D/inspect.html" "$E/smooth" "$E/meaning" "$E/scope" "$E/expanded1" "$E/expanded" "$E/blend" "$E/thread"
python3 -m wirevm.converse --models "$D/models/chat-thread.zip"
```

`/reset` starts another conversation. Use `--ask` repeatedly for a scripted session.
The diagnostic viewer checks the digest of each reviewed prompt and reply. Review new runs
independently. The original `smooth` reports use float32 summaries, except the follow-up panel.
The compact version rounds these features. Keep the two runs separate. A review uses columns
`session,turn,verdict,sha256` and SHA-256 of UTF-8 user text, LF, then reply. Sessions are keyed
by panel. To audit any extra suite run `python3 experiments/e10_chat/audit.py <result.json>`.
Only reviewed examples support reported relevance counts.

```sh
python3 -m wirevm.distribution "$D/models/assistant-smooth" "$D/models/chat-smooth.zip" > "$E/smooth/package.json"
CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=3 WIREVM_CACHE="$(mktemp -d)" python3 "$E/speed.py" "$D/models/chat-smooth.zip" > "$E/smooth/speed-cpu.json"
WIREVM_CACHE="$(mktemp -d)" python3 "$E/speed.py" "$D/models/chat-smooth.zip" > "$E/smooth/speed-cuda.json"
```

Run the latency tests with idle compute resources. These Python measurements include user feature
encoding and decodeNL on pre-read circuits. The single cold input and the subsequent reader batch
are timed separately. Warm generation excludes reader startup.

For the alternative E10 decoder used in `realize2.json`, run the following from the setup shell.

```sh
python3 -m wirevm.decode_nl --data soda-spacy-v1,everyday-spacy-v1,dialogue-memory,dialogue-service,dialogue-writing,dialogue-social --epochs 6 --out "$D/models/realize2/decodeNL.zip" > "$E/realize2.json"
python3 "$E/search_paths.py" --models "$D/models/chat-blend.zip" --out "$E/search"
python3 "$E/reviews.py" > "$E/reviews.json"
```

## E11 VSA-only pretraining

Run the setup at the top, then use the [E11 procedure](../experiments/e11_scale/README.md).
The pretraining and chat commands do not need Transformers, a MiniLM model or a question index.
Only reading new text requires soplang-nlu. Keep its spaCy settings identical to the dataset.
