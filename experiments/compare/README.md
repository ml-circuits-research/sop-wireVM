# Model comparison

The simulator replays the public circuits and four supplemental modules with separate held-out concepts.<br>
Two wire models share each of three menus and the development result selects the input for FunctionGemma.<br>
A separate static preview uses the selected weights for each run, with a shared input and independent sessions.

## Replay and training

Use Node 22, the project Python environment with CUDA, the dataset revision in [the input report](results/typed-inputs.json) and the sibling soplang-nlu checkout. Build the knowledge package and verify the [editor replay](../editor/circuits) and [supplements](../../tools/capabilities) first. The original release gates remain mandatory. If the window changes, rerun those reports. The refresh command accepts new digests only after the measured results are identical.

The following commands use a fresh comparison directory and the Linux shared memory filesystem. The generated arrays are a transient handoff for this run. Do not ship them. The simulator recomputes the signed arrays from the recipes. Each training process verifies the hashes of its inputs and the current contracts. The two wire models see the same turns in the same order. The language model uses the same sampled turns, grouped by token length.

```sh
source experiments/diagram_dialogue/env.sh
N=experiments/compare
source "$N/memory.sh"
python "$N/train.py" check
for arm in typed plain baseline; do python "$N/prepare.py" "$arm"; done
node "$N/export-menu.mjs" > "$DR/compare/packed.json"
python "$N/panel.py" control | node "$N/check-menu.mjs" "$DR/compare/packed.json"
python "$N/panel.py" paired > "$DR/compare/paired.jsonl"
node "$N/control.mjs" < "$DR/compare/paired.jsonl"
python "$N/check_test.py"
python "$N/release.py" assets manifest
bash "$N/queue.sh"
```

The wire models each run three passes with the lowest development loss selected. The language model runs one full pass. Predicted actions run in the same JavaScript transaction code in both evaluation and preview. Queries that exceed a context limit fail explicitly.

## Evaluation and preview

```sh
for arm in typed plain baseline; do
    for name in toolVSS wireVSS; do python "$N/evaluate.py" "$arm-$name" 12; done
done
python "$N/evaluate.py" toolLLM 16
arm=$(python -c 'import os,json;print(json.load(open(os.environ["DR"]+"/compare/choice.json"))["winner"])')
python "$N/longest.py" "$arm"
python -m http.server 8371 --bind 127.0.0.1 --directory "$DR/compare/preview" &
url=http://127.0.0.1:8371/
node "$N/chromium.mjs" "$url" test
for probe in search observed; do node "$N/chromium.mjs" "$url" "$probe" "$DR/compare/$arm-longest.json"; done
```

The ordinary test uses the same effect and reply criteria as the editor. Changes to secondary identity roles are compared as well. The two reserved subsets count turns with the corresponding argument in the supplied program. A complete mixed dialogue must succeed on every turn. The paired fixtures use the original seed and current executor to implement the expected diagram transitions. The English pattern-labelled WebMeet panel stays excluded.

The CPU wire tests run the packed browser kernels. The language test runs the preview GGUF locally through llama.cpp with one 4,096 token context per slot. The two dedicated browser latency records include the search result and then the entire observation trace, respectively. They measure runtime only.
