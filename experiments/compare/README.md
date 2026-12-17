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
node "$N/check-facts.mjs"
node "$N/control.mjs" < "$DR/compare/paired.jsonl"
python "$N/check_test.py"
PYTHONPATH="$N:$PYTHONPATH" python -c 'from evaluate import tests,json
for panel,groups in tests("typed"):
    if not panel:print(json.dumps(groups))' | node "$N/check-scorer.mjs" "$DR/compare"
python "$N/release.py" assets manifest
bash "$N/queue.sh"
```

Each wire fit saves three passes. The selector in `select.sh` executes the packed browser weights on development sessions while training continues. For each arm the highest number of solved development requests wins, with earlier passes breaking ties. The mean success fraction across the two small models selects the 66-operation menu for FunctionGemma, preferring plain in a tie. The previous loss-based results remain under `results/loss-selection`. They were seen before the owner changed the selection rule. No test metric enters the new selector. The language model runs one full pass. Predicted actions run in the same JavaScript transaction code in both evaluation and preview. Queries that exceed a context limit fail explicitly.

## Evaluation and preview

```sh
for arm in typed plain baseline; do
    for name in toolVSS wireVSS; do python "$N/evaluate.py" "$arm-$name" 12; done
done
python "$N/evaluate.py" toolLLM 16
for arm in typed plain baseline; do
    for name in toolVSS wireVSS; do python "$N/first_error.py" "$arm" "$name"; done
done
arm=$(python -c 'import os,json;print(json.load(open(os.environ["DR"]+"/compare/choice.json"))["winner"])')
python "$N/longest.py" "$arm"
python -m http.server 8371 --bind 127.0.0.1 --directory "$DR/compare/preview" &
url=http://127.0.0.1:8371/
node "$N/chromium.mjs" "$url" test
for probe in search observed; do node "$N/chromium.mjs" "$url" "$probe" "$DR/compare/$arm-longest.json"; done
```

The scorer control sends the verified translations and supplemental programs through the same prediction interface used for model output. It asserts agreement on every turn. The 240-dialogue control is separate. Neither control measures a learned model.

The ordinary test compares the effects on the current drawing and dialogue. It counts requests whose sole action is a catalogue reply separately. A catalogue choice already names the intent group. The phrasing within that group is free. For a library answer, compare the cited subject, property, values, sources and query direction. For a reported session finding, compare the subject, field, status, content and supporting turn. For unstructured replies outside the catalogue keep the editor's exact reply rule. This is a structured check, not a human judgement of open conversation. Changes to secondary identity roles are compared as well. The two reserved subsets count turns with the corresponding argument in the supplied program. A complete mixed dialogue must succeed on every turn. The paired fixtures use the original seed and current executor to implement the expected diagram transitions. The English pattern-labelled WebMeet panel stays excluded.

The test reports two views of each execution. `scores` is the strict effect used for selection. `content` allows a bijection of person IDs preserving participants, names, current facts, role edges, topic, pending question, clarification and any reported subject. For the same subject, field, direction and values it requires all expected value–source pairs and permits additional citations supporting exactly those values. It never substitutes a library fact for a session finding. The dialogue panel rules are unchanged. The catalogue subset uses exactly one `tool.dialog-reply` call in the reference, independent of the model prediction. Both views include the ordinary total and the same ordinary turns minus the catalogue. Supplementary turns are separate.

The CPU wire tests run the packed browser kernels. The language test runs the preview GGUF locally through llama.cpp with one 4,096 token context per slot. The two dedicated browser latency records include the search result and then the entire observation trace, respectively. They measure runtime only.

## Published editor of 17 December

[Release revisions](results/continued/site.json) tie the browser site to its code, source dataset and readers. The selected editor and comparison page use the same model bytes and simulator. A checkout of [the site tag](https://github.com/ml-circuits-research/nlu-demo/tree/editor-2026-12-17) needs only a static server. Verify the assets with `node scripts/build.mjs` there. The [reader tag](https://github.com/ml-circuits-research/soplang-nlu/tree/readers-2026-12-17.1) rebuilds the four deployed reader assets without historical run folders.

After the initial three passes and development evaluation, run `python experiments/compare/extend.py` and `python experiments/compare/package_selected.py` with the environment above. For each selected model run the following from the WireVM root. The second command checks that drawing and dialogue add up to the published scores before reporting results by the first reference operation.

```sh
model=typed-toolVSS
DR="$DR/compare/continued/verification" python experiments/compare/evaluate.py "$model" 12
DR="$DR/compare/continued/verification" python experiments/compare/domains.py "$model"
```

The long, separate job uses `experiments/compare/language-run.sh` within the training environment. Run the same command after an interruption. The job verifies the previous inputs, resumes from the last checkpoint and stops after a non-improving development interval. A staged site requires the browser and feedback checks before publication. Experimental remappings and second opinions stay outside this release.
