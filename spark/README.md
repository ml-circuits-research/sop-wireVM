# Chat experiments on the DGX Spark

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
