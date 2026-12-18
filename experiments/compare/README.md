# Model comparison

The simulator replays the public circuits and four supplemental modules with separate held-out concepts.<br>
Two wire models share each of three menus and the development result selects the input for FunctionGemma.<br>
A separate static preview uses the selected weights for each run, with a shared input and independent sessions.

## Training through pworker

Queue GPU training with [Ploinky Workers](https://github.com/AssistOS-AI/Ploinky-Worker/blob/main/docs/training.md). The [job definition](../../workflows/jobs/wirevm-small.md) takes an exclusive GPU window. The 48 GiB estimate reserves the launcher’s nominal 40% share of the roughly 120 GiB machine. The scheduler also keeps its own margin and uses a larger measured peak when available. Thirty minutes without training or evaluation progress triggers a stall. This is an operational timeout. Selection still uses autonomous effects.

Use the repository root and activate the training environment. The wrapper locates the workspace proxy and its home. Set `PWORKER_CLI` and `PWORKER_HOME` to override these locations. The probe needs the plain arm prepared below. It runs both wire architectures with gradients disabled and verifies the weight hashes. It writes no model weights.

```sh
source ~/nlp-venv/bin/activate
export PWORKER_HOME="$(realpath ../.pworker-home)"
cli=../external/Ploinky-Worker/bin/pworker.mjs
bash experiments/compare/queue.sh plan probe
bash experiments/compare/queue.sh submit probe
# Set id to the gpu-... value printed by submit.
node "$cli" gpu-job show "$id"
node "$cli" wait "$id"
node "$cli" gpu-job decisions
```

Use `plan` and `submit` separately for each approved stage. Omitting both arguments prints the probe plan. The CLI passes the explicit virtual environment to the proxy. The worker verifies its launch registration and OOM priority. It also holds a separate working-directory lock. The engine and approved inputs must be at the correct revisions on the worker's machine.

| Stage | Requires | Effect |
|---|---|---|
| `probe` | Verified plain wire arrays | Checks the first real batch for both small architectures, zero updates |
| `check` | Verified circuits, reader, local base model | Original comparison preflight. Also exercises the frozen language forward pass. No updates |
| `train` | Three signed preflight reports and prepared arms, assembled preview and panels | Trains both wire models on all three menus for three passes, then evaluates each pass on development and exports the winners |
| `continue` | Completed initial round satisfying the historical pass-3 selection checks | Extends the paired fits until their first non-improvement and writes the development choice |

Review `$DR/compare/worker/<stage>.json` together with the job's log and exit status. Each initial arm skips an already complete three-pass fit after checking its metadata. A partial initial fit can repeat work. Continuation validates per-pass weights and optimizer state before reusing them. It currently requires that pass 3 won for every initial fit. Do not force that assumption if another pass wins. Preserve prior releases, prepare fresh inputs in an isolated checkout for a new round, and use persistent disk for active arrays. After power loss verify the digests against `prepared.json` before restoring temporary files. The CLI never publishes a site. Language training is paused. The former automatic language invocation is archived.

## Replay and training

Use Node 22, the project Python environment with CUDA, the dataset revision in [the input report](results/typed-inputs.json) and the sibling soplang-nlu checkout. Build the knowledge package and verify the [editor replay](../editor/circuits) and [supplements](../../tools/capabilities) first. The original release gates remain mandatory. If the window changes, rerun those reports. The refresh command accepts new digests only after the measured results are identical.

The following commands use a fresh comparison directory on persistent disk. The generated arrays are a transient handoff for this run. Do not ship them. The simulator recomputes the signed arrays from the recipes. Each training process verifies the hashes of its inputs and the current contracts. The two wire models see the same turns in the same order. The language model uses the same sampled turns, grouped by token length.

```sh
source experiments/diagram_dialogue/env.sh
N=experiments/compare
export PYTHONPATH="experiments/editor:$PYTHONPATH" WIREVM_READER=rvss
# For a fresh full comparison, plan and submit check through pworker first.
# Wait for success before training. Existing checks must match current hashes.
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
bash "$N/queue.sh" plan train
```

After reviewing the plan, use `bash "$N/queue.sh" submit train` and wait for the job to finish. Each wire fit saves three passes. The selector in `select.sh` executes the packed browser weights on development sessions. For each arm the highest number of solved development requests wins, with earlier passes breaking ties. The mean success fraction across the two small models selects the 66-operation menu for FunctionGemma, preferring plain in a tie. The previous loss-based results remain under `results/loss-selection`. They were seen before the owner changed the selection rule. No test metric enters the new selector. This run covers the two small models only. Predicted actions run in the same JavaScript transaction code in both evaluation and preview. Queries that exceed a context limit fail explicitly.

## Evaluation and preview

```sh
for arm in typed plain baseline; do
    for name in toolVSS wireVSS; do python "$N/evaluate.py" "$arm-$name" 12; done
done
for arm in typed plain baseline; do
    for name in toolVSS wireVSS; do python "$N/first_error.py" "$arm" "$name"; done
done
```

Historical language-only checks, for a separately staged language model.

```sh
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

After the initial three passes and development evaluation, plan and submit the `continue` stage through pworker. After success run `python experiments/compare/package_selected.py` with the environment above. For each selected model run the following from the WireVM root. The second command checks that drawing and dialogue add up to the published scores before reporting results by the first reference operation.

```sh
model=typed-toolVSS
DR="$DR/compare/continued/verification" python experiments/compare/evaluate.py "$model" 12
DR="$DR/compare/continued/verification" python experiments/compare/domains.py "$model"
```

The historical language trainer is paused. A future approved run needs its own pworker kind with a verified recovery checkpoint. The job verifies the previous inputs, resumes from the last checkpoint and stops after a non-improving development interval. A staged site requires the browser and feedback checks before publication. Experimental remappings and second opinions stay outside this release.
