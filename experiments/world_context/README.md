# Long contexts in toolVSS and wireVSS

Use [full development outcomes](results/development.csv) for the original selection rule. The [stress probes](results/probes.csv) are controlled comparisons on development requests. They do not estimate arbitrary dialogue performance. The [multipart audit](results/multipart.csv) requires every displayed part. [Training and input stamps](results/inputs.json) bind the results to the weights, optimizer, slot order and sources.

## Outcomes by use case

Start with the [autonomous test table](results/cases-test.csv) and [development table](results/cases-dev.csv). Each case ID links conceptually to the [catalogue](../use_cases/README.md). The same request can hit several rows. Each row gives original training examples, normalized distinct training texts, evaluation denominator, successes at the two-hop parent, successes after the retained continuation, wins, losses and joint failures. For a zero denominator we leave the percentage-point difference blank. A row describes the reference task. It does not establish which tool caused the failure. Reviewers can trace examples in [the source index](../use_cases/results/coverage.csv).

The selection rule uses all autonomous development requests. Both held-out reports describe the final **retained** recipe for transparency. For wireVSS it won selection over the parent. For toolVSS it lost, so the test row is descriptive only. Both parent models differ from the original continuation control, which received 352 further updates. The public toolVSS has a different parent architecture. The [wireVSS](results/paired-wireVSS-test.json) and [toolVSS](results/paired-toolVSS-test.json) intervals resample source sessions 10,000 times. They cover variation between these sessions at one seed. This frequently examined test does not establish performance on new human requests.

[Multipart test](results/multipart-test.csv) holds out 54 separate generated sessions. Restored replays the correct initial turns, own uses only model predictions from the empty board. Both require strict final state and every line of the response. ContextOK requires strict reference effects on every setup turn. Complete also requires final success. Both counts final success under both conditions. The 54 are outside the 28,972 common requests and the 240 scripted dialogues.

## Denominators

* The original common training split after holding out whole sessions contains 864,502 target requests in 507,701 sessions. The four older additional modules are outside this denominator. A target is one user message. Prior turns are committed user messages. Prior size is the length of context(host,state) before reading that message. It excludes the catalogue, current syntax, values, private undo stack and results of the current program.
* [editor-context-v1](https://github.com/ml-circuits-research/sop-llm-dataset/tree/b0cd4123/dataset/assistant/editor-context-v1) stores 2,048 distinct prior histories made from 34–48 unrelated first-person or assistant-related introductions in training. Each introduction was actually executed from the previous saved state. The target's original board is retained. Every combined session must replay and preserve both histories, active claims, identities, references, undo state, SVG and response. The only text variation accepted is a clock-selected realization of the exact same catalogue choice. An attempted pairing that changes the intended answer may try three other histories, then retains the original input. These are synthetic distractors. They are much less diverse than natural conversations. Multiple requests may see the same history.
* The pilot takes a fixed tenth by source session. Each branch has 84,903 common slots and 4,990 additional slots, 89,893 targets and 352 updates. Each architecture starts with its own epoch 4 two-hop weights and optimizer. Order and training clock are paired within architecture. This is a partial continuation. It does not replace the full training split.
* Original uses ordinary inputs throughout. History changes 58,430 of the 84,903 inputs by adding an accepted prior world. Combined also replaces the 4,990 extra slots with four open simulation cohorts (4,554 requests) and 436 compound requests. These are executor-validated teacher proposals, with no guarantee of human agreement. The fourth branch, compound, uses the same history intervention and 4,990 multipart presentations. Of 4,554 additional slots 4,501 get a distinct compatible history for that session, 53 keep their short original. This branch changes the training mixture. Its [bindings](https://github.com/ml-circuits-research/sop-llm-dataset/tree/fb9c2102/dataset/assistant/editor-compound-context-v1) contain 337 distinct texts, not 4,990 original intentions.
* In the first two branches the draw of 4,990 control examples includes just 42 examples from identity, implicit, knowledge and paired. Combined and compound omit these four modules altogether. Retained restores their weighted share of total presentations, replacing 3,931 short common targets (2,042 identity, 471 implicit, 1,091 knowledge and 327 paired) while keeping every long common target and all 4,990 multipart slots. Comparing this branch to original changes several variables. Attribution to just one is unsupported. [Exposure by operation](results/exposure.csv) uses exact training IDs. See the [column guide](../use_cases/README.md).
* The release rows use the exact demo archive hashes. The published toolVSS uses one propagation step at epoch 7. The pilot uses two steps for both architectures. Compare original against history for an isolated training intervention. Comparisons to the release are descriptive.

## Independent checks on development

The edit probe takes the first 240 distinct eligible development drawing requests in deterministic source order. It has 240 different sentences. The recall probe uses 240 introductions followed by a question about the saved fact. The question bank has 92 distinct texts. In the long condition 34–48 different introductions intervene. All donors come from development. The short and long inputs of each pair share the exact request, reader output and intended effect. The executor verifies the reference in both contexts before a policy runs. The prior world is given to the model at the start of each probe. No correct call is supplied during the request.

Seen and unseen refer to exact text in the original common train split. They do not establish template independence. All 240 drawing requests and 180 of the 240 delayed questions are unseen by this criterion. Development includes repeated roles, questions and shared donor pools. Never sum overlapping rows. Gains and losses compare request IDs against original.

The separate 53 multipart development targets start from correct preconditions after replaying their own context-only rows. The strict column is the existing global scorer. The answer column checks every displayed line against the recorded UI output. The ok column requires both and is intentionally sensitive to phrasing and order. Prefix counts a committed, nonempty and strictly shorter operation sequence matching the beginning of the reference. Bound requires identical argument names and pointers too. A different program can be valid. Failing exact text is insufficient to call every answer wrong.

The [two-question rows](results/double-questions.csv) show all 12 generated development examples for every comparison. Unordered equality is an audit flag. Some requests explicitly specify order. Lookups records only arguments to frame-lookup.

The [independent transfer panel](../augmentation/transfer/README.md) is a separate reporting measure. Compare the original and retained partial continuations at equal update count, irrespective of selection. The same 515 previously reviewed Sol turns in 152 sessions are scored with accumulated predicted state, then with the reference state restored at every turn. Each model chooses all its own calls. Context-only turns also change the session. The restored pass isolates how well it can act given the right starting point. Exact multipart training utterances after case and whitespace normalization and session IDs are checked for overlap. Template independence from the entire pretraining corpus is unknown. These simulations were previously examined. They are not a blind human test.

The [transfer reports for toolVSS](results/transfer-toolVSS.json) and [wireVSS](results/transfer-wireVSS.json) include the actor, module, tags and trace hashes. They compare original with retained, independent of the development selection.

## Rebuild

Use the root environment and [reference round](../references/README.md), the typed input cache, the frozen two-hop reference banks, the four replayed open cohorts and the two released archives. Keep caches in a fresh external directory. The recipe assignments, hashes and source modules are in the sibling dataset repository. The materialized arrays are rebuildable. Execution and validation use the same JavaScript code as browser inference.

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export R="$(realpath "$DR")/references-round" WIREVM_READER=rvss
export PYTHONPATH="experiments/references:experiments/augmentation:experiments/augmentation/transfer:experiments/compare:experiments/editor:$PYTHONPATH"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 WORKDIR="$R/world-context"
W=experiments/world_context
mkdir -p "$WORKDIR"
set -eo pipefail
python -B "$W/sources.py"
for k in 0 512 1024 1536
do
  node "$W/history.mjs" 512 "$k"
done
python -B "$W/split.py"
for k in {0..9}
do
  node "$W/verify.mjs" "train-$k.gz" "out-$k.json" | gzip -1 > "$WORKDIR/verified-$k.gz"
  node "$W/pack.mjs" "$k" | gzip -1 > "$WORKDIR/pack-$k.gz"
  node "$W/pack.mjs" "$k" alternates | gzip -1 > "$WORKDIR/recover-$k.gz"
done
python -B "$W/prepare.py"
python -B "$W/supplements.py" ../sop-llm-dataset/dataset/assistant/editor-multipart-v1
python -B "$W/requests.py"
for k in {0..3}
do
  node "$W/compound.mjs" "$k" 4 | gzip -1 > "$WORKDIR/compound-$k.gz"
done
python -B "$W/compound.py"
```

Run [wirevm-world-context](../../workflows/jobs/wirevm-world-context.md) through PWorker. After it completes run [wirevm-compound-context](../../workflows/jobs/wirevm-compound-context.md). Finally run [wirevm-retained-context](../../workflows/jobs/wirevm-retained-context.md). The measured job IDs are gpu-9a49b6ddb542, gpu-ef59b2070a8a and gpu-a55236009b83, respectively. The second verifies the original starting weights, optimization step, permutation and update count. The scheduler protects training and refuses a stale source or cache.

```bash
python -B "$W/dev.py"
node "$W/panel.mjs"
python -B "$W/overlap.py"
for model in toolVSS wireVSS
do
  for arm in original history combined released
  do
    node "$W/probe.mjs" "$model" "$arm"
    node "$W/probe.mjs" "$model" "$arm" --parts
  done
  node "$W/probe.mjs" "$model" compound --parts
  for arm in compound retained
  do
    for k in {0..5}
    do
      SHARDS=6 SHARD=$k node "$W/probe.mjs" "$model" "$arm"
    done
  done
done
python -B "$W/metrics.py"
python -B "$W/multipart_report.py" --prepare
for model in toolVSS wireVSS
do
  for arm in original released retained
  do
    node "$W/probe.mjs" "$model" "$arm" --test
  done
done
python -B "$W/multipart_report.py"
python -B "$W/test_exposure.py"
python -B "$W/exposure.py"
export PANEL="$R/augmentation/independent-transfer"
export TAGS=../sop-llm-dataset/dataset/assistant/simulated-reviews-v1/simulated-conversation-human-sol-new-dialogue-transfer-v1/tags.csv
for model in toolVSS wireVSS
do
  python -B "$W/final_check.py" "$model"
  cp "$WORKDIR/runs/$model/retained/5/test.json" "$W/results/test-$model.json"
  python -B "$W/transfer_check.py" "$model"
  cp "$WORKDIR/transfer-$model/scores.json" "$W/results/transfer-$model.json"
done
# Build the input cache as described in experiments/use_cases/README.md first.
for split in dev test
do
  PYTHONPATH="experiments/use_cases:$PYTHONPATH" python -B "$W/outcomes.py" "$split"
done
```

Run the independent continuation audit with `PYTHONPATH=experiments/simulated_conversation:$PYTHONPATH python -B "$W/depth.py" MODULE`. Its input is a verified continuation archive. This count is separate from training. A candidate still needs the normal curation and replay checks. A session using a withheld concept stays out of this comparison, even if many individual turns are sound.

Reproduce [seven further continuations](results/continuations.json) in source order with the dataset at [b9a533ca](https://github.com/ml-circuits-research/sop-llm-dataset/tree/b9a533ca/dataset/assistant).

```bash
PYTHONPATH=experiments/simulated_conversation:$PYTHONPATH python -B "$W/depth.py" \
  ../sop-llm-dataset/dataset/assistant/simulated-conversation-human-continue-2-{0,2,4}-v1
```

The first pairing pass checks literal equality, including the response. Packing then separately tests equivalent catalogue realizations and alternatives. The original raw pass ran before the catalogue exception was added. Rebuilding the first 50,771 sessions with the explicit two stages reproduced the entire first uncompressed verification shard byte for byte. The saved edition retains the historical builder hashes. Always rebuild in a new work directory after source changes, compare the assignment and pilot array digests and retain the fresh code hashes. Training rejects caches with stale source hashes.

## Supervision of earlier turns

The [separate index](https://github.com/ml-circuits-research/sop-llm-dataset/tree/e8b045fd/dataset/assistant/editor-multipart-steps-v1) identifies all 1,068 earlier requests in the 436 multipart training sessions. For steps, the existing encoder visits each original setup once, using its own prior state. The final target is kept exclusively in the multipart bank. The trial replaces an equal number of short common slots. See [development only](results/setup-dev.csv) and [optimizer and sample digests](results/steps-inputs.json). Do not add these 1,068 to the underlying number of distinct user requests in the parent data.

```bash
mkdir "$WORKDIR/steps"
for f in "$WORKDIR"/{recover-*.gz,verified-*.gz,donors.jsonl,histories-*.jsonl}
do
  ln -s "$f" "$WORKDIR/steps/"
done
WORKDIR="$WORKDIR/steps" python -B "$W/prepare.py"
python -B "$W/step_data.py"
# Run workflows/jobs/wirevm-steps-context.md through PWorker after retained.
for model in toolVSS wireVSS
do
  for arm in retained steps
  do
    node "$W/probe.mjs" "$model" "$arm" --context
  done
done
python -B "$W/steps_report.py"
```

The first launch gpu-66b4a0c40097 refused a stale builder hash before training. The metadata loader now reads the chosen directory for both inputs and digests. Repacking all ten partitions reproduced every assignment and array digest. Only builder hashes changed. The replacement launch is gpu-62a2d558dbb9.

## Second comparison and release

The [review table](results/review.csv) joins case definitions to the inputs of steps and to both models after 352 updates. [Exposure by operation](results/exposure.csv) independently checks every operation count. The [case guide](../use_cases/README.md) defines the counts and their limits. The predictions in [development](results/cases-steps-dev.csv) and [test](results/cases-steps-test.csv) compare two independent continuations of epoch 4. They share initialization, optimizer, number of updates and order of slots. The treatment replaces short common examples. It changes both the supervision of earlier turns and the operation mix.

The transfer runs reuse the earlier retained verdicts after binding the source report, full verdict digest, checkpoint, panel and category per request. Each new model runs independently from the beginning of every session, and again with prior state restored. The [wireVSS](results/transfer-steps-wireVSS.json) and [toolVSS](results/transfer-steps-toolVSS.json) results include overlap with the earlier requests added to training. No normalized text matches these 515 supervised evaluation requests. Prior use of this panel for reporting makes it unsuitable as a blind confirmation.

After the preceding rebuild commands, including the first transfer pass and the frozen use case cache, run the following.

```bash
for model in toolVSS wireVSS
do
  for k in {0..5}
  do
    SHARDS=6 SHARD=$k node "$W/probe.mjs" "$model" steps
  done
  node "$W/probe.mjs" "$model" steps --test
  python -B "$W/final_check.py" "$model" steps
  cp "$WORKDIR/runs/$model/steps/5/test.json" "$W/results/test-steps-$model.json"
  python -B "$W/transfer_check.py" "$model" --steps
  cp "$WORKDIR/transfer-steps-$model/scores.json" "$W/results/transfer-steps-$model.json"
done
python -B "$W/metrics.py" --steps
python -B "$W/multipart_report.py" --steps
python -B "$W/exposure.py"
export PYTHONPATH="experiments/use_cases:$PYTHONPATH"
for split in dev test
do
  python -B "$W/outcomes.py" "$split" --steps
done
python -B "$W/review.py"
```

[First release check](results/browser-retained.json) used nlu-demo at 1b514d7. [Second release check](results/browser-steps.json) used ae94ed0. From a workspace containing that exact sibling revision, run the matching recipe. The stage is a new directory outside the repositories. Verification serves the staged demo locally and compares browser traces against the selected development archive. Provider requests in this browser check are mocks.

```bash
recipe=steps  # or retained for the earlier build
stage=$(python -B "$W/stage.py" "$recipe")
node experiments/references/release-check.mjs "$stage"
```

Release [0d4086d](https://github.com/ml-circuits-research/nlu-demo/commit/0d4086de3e8ce9c2c42cb24fc4925a196c9cbdac) uses the steps wireVSS checkpoint, selected by development. The comparison page keeps the parent and retained variants. toolVSS steps lost on development and is present only in the offline reports.

## From an empty world to the final request

[Per session](results/long-requests.csv) · [Results](results/long-development.csv) · [Input hashes](results/long-inputs.json)

This synthetic development diagnostic runs after release. It exercises all 53 multipart development sessions with 34–48 unrelated fact introductions before the original setup. Every introduction is from development. The program comes from executing the original example and translating it through the standard typed adapter. Session assignment uses a deterministic source ID hash. Every later reference step must preserve the original effect and the added facts. Every displayed line must also match. The first 47 histories passed at fixed length. In the six remaining greetings the clock changed the displayed text. A second pass tried the other lengths in range for those six only. Both passes run without consulting predictions. The code fails if any session disappears, appears twice, or changes its reference answer.

Starting from the empty world, the model handles the entire prefix. It gets no transcript. `prior` counts all requests before the final one, including the original setup. `correct` counts matching global effects on those turns. `first_failed` counts sessions already diverging on the very first introduction. `long_before_last` measures the actual predicted world just before the multipart request. `visible` checks all delivered lines of the last answer. `effect` checks the ordinary strict score, `own` requires both, and `complete` also requires every prefix effect. `restored` repeats only the final request from the correct large world. The prior requests here are deliberately repetitive and the answer comparison is literal. Report these 53 separately from the common test and from the 54 short multipart test sessions.

```bash
node "$W/long_sessions.mjs" prepare
node "$W/long_sessions.mjs" prepare --remaining
for model in toolVSS wireVSS
do
  for arm in released steps
  do
    for k in {0..3}
    do
      SHARDS=4 SHARD=$k node "$W/long_sessions.mjs" "$model" "$arm"
    done
    SHARDS=1 SHARD=0 node "$W/long_sessions.mjs" "$model" "$arm" --remaining
  done
done
python -B "$W/long_sessions.py"
```

## Growth experiment

This test asks whether an identical training request benefits from exposure while a factual history is still growing. [Training recipes](https://github.com/ml-circuits-research/sop-llm-dataset/tree/92a9f51d/dataset/assistant/editor-history-steps-v1) preserve 84,031 replayed steps. There are 13,066 distinct source texts. The learner sees only the earlier public wires and the current syntax. The source and turn hashes support independent replay. These are deliberately unrelated role introductions. They are unsuitable as a proxy for a real conversation.

Run after the steps experiment, from the environment above. Use a fresh growth directory for each reconstruction. Run the declared job once through PWorker, after inspecting the plan. The job binds to the published data digest, verifies the shared parent weights and optimizer, then checks the order, number of decisions and updates. It leaves the previous model files untouched.

```bash
python -B "$W/growth_source.py"
for k in {0..11}
do
  node "$W/growth_replay.mjs" "$k" 12 &
done
wait
python -B "$W/growth_data.py"
cmp "$WORKDIR/growth/supplements.json" ../sop-llm-dataset/dataset/assistant/editor-history-steps-v1/edition.json
export PWORKER_HOME="$(realpath ../.pworker-home)"
cli=../external/Ploinky-Worker/bin/pworker.mjs
params=(--kinds "$PWD/workflows/jobs" --kind wirevm-growth-context --name wirevm-growth-context
        --param "root=$PWD" --param "venv=$VIRTUAL_ENV")
node "$cli" gpu-job plan "${params[@]}"
node "$cli" gpu-job submit "${params[@]}"
```

The 2,042 matched examples come only from unmodified short steps slots. Select an occurrence by hashing the history and turn identifiers, skipping turn zero and used occurrences. Require identical text, syntax and source program. Leave the board untouched, apply the actual preceding memory to the original board, and validate the effect, all prior claims, the answer and the identity of each pointer after its offset moves. A shorter history is eligible even if it has fewer than 100 wires. The point is to cover intermediate lengths. The experiment preserves 89,893 presentations. It adds 617 to the long-context count. A matching slot is a presentation, not an independent sentence.

### Measuring the effect

```bash
export PYTHONPATH="experiments/use_cases:$PYTHONPATH"
for model in toolVSS wireVSS
do
  for k in {0..7}
  do
    SHARDS=8 SHARD=$k node "$W/local.mjs" "$model" steps
    SHARDS=8 SHARD=$k node "$W/local.mjs" "$model" growth
  done
  for k in {0..3}
  do
    SHARDS=4 SHARD=$k node "$W/long_sessions.mjs" "$model" growth
  done
  SHARDS=1 SHARD=0 node "$W/long_sessions.mjs" "$model" growth --remaining
  python -B "$W/transfer_check.py" "$model" --growth
  cp "$WORKDIR/transfer-growth-$model/scores.json" "$W/results/transfer-growth-$model.json"
done
python -B "$W/long_sessions.py" --growth
python -B "$W/local.py"
python -B "$W/outcomes.py" dev --growth
python -B "$W/review.py" --growth
```

The incremental measure covers exactly 2,184 introductions in the same 53 frozen development sessions. It excludes the 130 setup actions and 53 final requests. The two independent runs must reproduce the same first divergence per session. Each local check follows the assistant's own state and requires the exact owner, role, field, category, value and speaker. Clean additionally requires a new journal entry, preservation of positive facts and unchanged board and focus. It does not check phrasing, topic, or every other latent field. Kept measures how many facts are still correct after the last introduction. Strict compares the whole ordinary effect after each step. A first call difference can still give a correct effect. Seen means that the literal was a role argument in the typed training programs or in the added multipart source. This is a vocabulary split within a synthetic stress test. The same term can occur in several sessions. Actual world depth depends on the predictions. Use session and turn to compare models, since the long subgroup can change membership.

## Training candidates for corrections and clarifications

Rebuild from the original train groups and donors in a fresh working directory. Use the same environment as the base experiment. The inventory subtree must be absent on the first run. The output goes under WORKDIR/inventory/editor-reference-inventories-v1. Check the two uncompressed CSV digests against the [published module](https://github.com/ml-circuits-research/sop-llm-dataset/tree/367927f4/dataset/assistant/editor-reference-inventories-v1).

```bash
python -B "$W/inventory_source.py"
for k in 0 128 256 384
do
  WORKDIR="$WORKDIR/inventory" node "$W/history.mjs" 128 "$k"
done
for k in {0..7}
do
  node "$W/inventory.mjs" "$k" >"$WORKDIR/inventory/replay-$k.jsonl"
done
python -B "$W/inventory_data.py"
```

The [coverage table](results/inventory.csv) counts alternative training inputs, without changing the 89,893 presentations in growth. One prefix without people is assigned by the source and session identifier alone. The recipe hash also distinguishes different boards. The original episode remains available even if the extra prefix makes the target invalid. A single changed effect, claim, answer, topic, clarification or collision invalidates the extension for that entire episode. No new test examples are inferred from these rows.

## How much fits before the next decision

```bash
PYTHONPATH="experiments/simulated_conversation:$PYTHONPATH" python -B "$W/positions.py"
```

[Summary](results/simulated-positions.json) · [One row per attempted choice](results/simulated-positions.csv). Includes the five open training modules and three continuations. Public state ends before the current channel.turn. Previous turns count the committed clock, including the upstream session when a continuation starts. Read the initial marker and each additional choose after an accepted action. Include STOP and failed attempts. Check the complete sequence of stored public prefixes, every added result, final encoded length and archive digests. Rebuild the first turn in every session through the JS executor and encoder as a cross-check. To also re-execute all later turns append --replay-all. Only the default check is reported. The maximum for a request counts positions when a prediction is required. The last accepted action of a rolled-back request may publish other wires after its final decision. The cases in committed_requests are successful transactions, including those repaired after a failed attempt. These are available examples before split exclusions or semantic review.

The 256, 384, 448, 512 and 576 cut points are measured capacities. A count of zero above a capacity says nothing about the model's ability to use that much context.

## Connected diagrams preceding unrelated dialogue

From the base training stream in a fresh working directory, build the board overlay independently of the inventory overlay.

```bash
python -B "$W/board_source.py"
dir="$WORKDIR/boards-v1"
for k in {0..3}
do
  node "$W/board_edits.mjs" "$k" > "$dir/edits-$k.jsonl"
done
python -B "$W/board_plan.py"
for k in {0..3}
do
  node "$W/boards.mjs" "$k" 4 > "$dir/solved-$k.jsonl"
done
python -B "$W/board_data.py"
cmp "$dir/editor-board-histories-v1/edition.json" ../sop-llm-dataset/dataset/assistant/editor-board-histories-v1/edition.json
```

[Counts by family](results/boards.csv). The number of objects is sampled uniformly from 50–80 so two public wires per object clear 100 while leaving room for the current request and results. The node count is sampled between 18 and half the object count rounded up. A spanning tree is grown before adding cross-links. Property changes are optional, including those rejected at execution. The 128 histories amortize drawing work over 1,600 distinct source sessions. These choices deliberately exercise the window. They are not estimated usage frequencies. We do not teach an old action after a new world has made it invalid. The current version accepts all 1,600 dialogue sessions after this substitution.

## Release 0603b0aac9ef98fc

Run after selecting on development and installing the sibling nlu-demo build at 1bf7820 or its documentation update d17db75. The [public table](results/review-public.csv) combines the actual public defaults, one row per case per model. It checks catalog IDs, split counts, development selection, test counts, scores and SHA-256 against both deployed zip files. Reproduce from the checked-in inputs with the last command alone.

```bash
for model in toolVSS wireVSS
do
  python -B "$W/final_check.py" "$model" growth
  cp "$WORKDIR/runs/$model/growth/5/test.json" "$W/results/test-growth-$model.json"
done
PYTHONPATH="experiments/use_cases:$PYTHONPATH" python -B "$W/outcomes.py" test --growth
python -B "$W/release_review.py"
```

## Matched reference prefixes

Predeclared in PLAN.md at 18da2e6c. Rebuild both training overlays in the previous sections. Keep the original steps continuation and sibling dataset editions available. These 4,882 positions have the same texts, current syntax and desired actions as their steps controls. 4,420 now have a non-person inventory and 462 a connected board. A lookup uses the full recipe digest, including the original board. The drawing precedes the added memory. Its existing node pointers stay fixed. Other dynamic pointers shift by the measured difference in length. Check the type and position of each recorded pointer against the original bank, including STOP. Compare [the resulting array hashes](results/referents-input.json). The original policy's shared fallback for unseen reference roles is preserved on both training and runtime paths. A hash for such an edge in the bank log denotes the role of a wire reference, unrelated to the experiment on lexical evidence for nouns.

```bash
python -B "$W/referent_source.py"
for k in {0..4}
do
  node "$W/referent_replay.mjs" "$k" 5 > "$WORKDIR/referents/part-$k.jsonl"
done
python -B "$W/referent_data.py"
cmp "$WORKDIR/referents/supplements.json" "$W/results/referents-input.json"
params=(--kinds "$PWD/workflows/jobs" --kind wirevm-referents-context --name wirevm-referents-context
        --param "root=$PWD" --param "venv=$VIRTUAL_ENV")
node "$cli" gpu-job plan "${params[@]}"
node "$cli" gpu-job submit "${params[@]}"
```

The CPU preflight reproduced 89,893 training presentations, 245,004 decisions and the same order digest as steps. The new targets contain 2,168 normalized texts, 1,239 programs with dialog-resolve, 139 with dialog-pick and 117 with dialog-correct. These are overlapping counts. The input audit bounds every decision at 208 positions and the largest visible world at 176 wires. The full run checks the order and the same optimizer checkpoint for each model.

### Per-request comparisons for the referents and role experiments

Run from the repository root with the paths in this guide. Both studies use the policy's own state on the complete development set for selection. Keep the two studies separate. The roles experiment changes observations from the first optimizer update. Referents substitutes 4,882 verified longer worlds at the original positions in the steps continuation.

The extra paired dialogue probe freezes all nine development families named `talk-reference-*`. It pre-executes the same development drawing pool in different orders, skipping incompatible edits. A distinct history need not contain new words or new objects. Before using any model, the probe verifies the original effects, answers, mention timestamps and the intact supplied board. The extra setup is a fixture. The policy then handles the entire original dialogue including the 269 scored selection detours. In the separate restored condition every request starts from the reference state. A pass requires the ordinary strict effect and the exact delivered response. Report 95% intervals in percentage points by resampling whole sessions in pairs, 10,000 draws with seed 731. Keep these diagnostic scores out of model selection.

```bash
W=experiments/world_context
for k in {0..7}
do
  node "$W/reference_panel.mjs" freeze "$k" 8
  node "$W/reference_panel.mjs" score "$k" 8 wireVSS/steps toolVSS/growth toolVSS/steps
done
python -B "$W/reference_panel.py"
for k in {0..7}
do
  node "$W/reference_panel.mjs" first "$k" 8 toolVSS/growth
done
python -B "$W/first_reference.py"
# After both scheduled fits complete
for k in {0..7}
do
  node "$W/reference_panel.mjs" score "$k" 8 wireVSS/referents toolVSS/referents
done
python -B "$W/reference_panel.py" --referents
PYTHONPATH="experiments/use_cases:$PYTHONPATH" python -B "$W/outcomes.py" dev --referents
```

The same transfer and final checks as growth accept `--referents` and `referents`, respectively. Both compare with the original steps archive. The already frozen independent panel contributes no training examples.

The role classifier observes sourced noun types through the same JS policy used to prepare the training bank. The following parity check reruns only the first batch of development at epoch 1. Without `--check` the script requires a completed, development-selected fit and scores the selected checkpoint only. The native comparison isolates the observation change. The public comparison uses the later continuations, so it mixes interventions.

```bash
for m in toolVSS wireVSS
do
  PYTHONPATH="experiments/role-observations:$PYTHONPATH" python -B "$W/role_checkpoint.py" "$m" --check
done
```

### Can a longer window cover the saved prefixes?

```bash
PYTHONPATH="experiments/simulated_conversation:$PYTHONPATH" python -B experiments/world_context/window.py
```

[Raw timings](results/window.json) use the 8 frozen training modules in [the length audit](results/simulated-positions.json). Pick the longest successful STOP prefix below or at each multiple of 64 through 512, keeping the first on ties. Rebuild each public SOP prefix, including all call groups and their actual results. Check the size against the archived encoder measurement. All eight prefixes represent distinct requests. Only one prefix represents each size. These are timings on those requests, without an estimate for the entire distribution.

The runner uses Node and the portable Wasm kernel on the DGX CPU while training and concurrent scoring are active. It times one cold decision with the whole visible prefix, after model load, parsing and warmup. The 25 samples per prefix rotate through sizes. Scheduling adds substantial variation. The timing says little about a different user's browser. The toolVSS weights can be used unchanged. For wireVSS a scratch archive adds randomly initialised positional embeddings from index 256 onwards. It is never shipped. The old 256-position models reject the longer requests. For all eight in-range model/input combinations the script requires exactly identical logits, argument scores and actions. Nothing in this measurement establishes accuracy on new positions.

### Interleaved returns

[Training recipes](https://github.com/ml-circuits-research/sop-llm-dataset/tree/e5772352/dataset/assistant/editor-interleaved-v1) and [audit by family and length](results/detours.csv). Rebuild boards-v1 first, then run the following commands on an unused output directory. Shards 0–5 are independent.

```bash
W=experiments/world_context
python -B "$W/detour_source.py"
for k in {0..5}
do
  node "$W/detours.mjs" "$k" 6 > "$WORKDIR/detours/replay-$k.jsonl"
done
python -B "$W/detour_data.py"
```

The sample uses every first occurrence of a pure training session in the six reference families listed in detour_source.py. Inserting a drawing immediately before a question about an object could change what “it” means. Object and mixed person/event pronouns are outside this experiment. Unknown referents have no previously established person to resume. Sessions with existing drawing edits are out of scope here. The earlier board overlay covers mixed person and object references separately.

For each dialogue, the hash of the source and session chooses a gap from 1, 2, 3 and 10 and a compatible training board. The first three settings correspond to short interruptions, the last tests a return after ten intervening user turns. Choose only boards with more than 100 public wires before the gap begins. Run the board up to the cut, execute the opening of the original dialogue, finish the board, then return to the dialogue. For ambiguity this specifically delays the choice until after the edits. After every action check public hashes, true turn numbers, memory, drawing and response. The pre-existing labels may still be semantically noisy. These are recombinations of training utterances. The 50,475 rows are neither new language nor independent human observations.

In the table, `all` is the sum of `edit` and `dialog`. `resume` is a subset of dialogue with one return per session. Its six case rows and its four gap rows are two alternative partitions. Count a unique input by the public state digest and exact current text and syntax. This detects 16 duplicates, with no conflicting source program, state transition or answer. The textual diversity measure folds case and whitespace.

### Finding the first divergence

[Strict effects and delivered text](results/panel-public.csv) · [inputs and archives](results/panel-public.json) · [first error](results/first-public.csv) · [kind mismatches and large-board proposals](results/first-public.json). Of the 2,429 requests, 2,160 concern dialogue and 269 select a node. All count. The 45 prior edits per session are setup. The original board has eight nodes. Each enlarged board reaches 53 nodes. The 540 different prefixes share a pool of commands. This experiment does not sample arbitrary board sizes.

For the original drawing the script verifies all 2,429 verdicts per model against the existing autonomous development traces. It groups subsequent failed pronoun turns by the first failure in their session. The columns for same text and identical program are diagnostic. A fact stored under the wrong type or subject can produce a good answer this turn and a wrong answer later. A first divergence in an earlier turn does not on its own establish causality. `no_previous_failure` counts successful pronoun requests before any failure. Its sessions column is zero because it represents no failure. A request with a wrong result still fails the original score.

A separate rerun counts the actual first tool and any change to the drawing for the 540 enlarged-board openings with toolVSS growth. It checks the refusal and success flags against the paired experiment. Scoring executes automatically. The interactive browser [asks before adopting a removal](../compare/ui/reset-consent.mjs). The [test for a deletion followed by a dialogue answer](../../tests/js/model-removal.test.mjs) checks both acceptance and rollback.

### Paired continuation after an interruption

Use the [pinned input report](results/detour-input.json) to check the banks before submitting. Keep the same `WORKDIR`, Python path, data checkout and source shards as in Interleaved returns. The commands below begin after building that edition. Run once on fresh bank destinations.

```bash
for k in {0..5}
do
  node "$W/detours.mjs" "$k" 6 --pairs > "$WORKDIR/detours/bank-$k.jsonl"
  node "$W/detour_openers.mjs" "$k" 6 > "$WORKDIR/detours/open-$k.jsonl"
done
python -B "$W/detour_bank.py"
python -B "$W/detour_trial.py" --cpu
git diff --exit-code -- "$W/results/detour-input.json"
opts=(--kinds "$PWD/workflows/jobs" --kind wirevm-dialogue-returns --name wirevm-dialogue-returns
      --param "root=$PWD" --param "venv=$VIRTUAL_ENV")
node "$cli" gpu-job plan "${opts[@]}"
node "$cli" gpu-job submit "${opts[@]}"
```

Start from each architecture's epoch 4 weights and AdamW state. The first 89,893 slots have the steps curriculum. Add 6,011 distinct opening turns, 6,027 delayed returns and 2,698 board edits. Each arm presents all 104,629 slots once in identical batches. The sole treatment for the 14,736 additions is the prior state. First actions, exact user text, syntax and semantic arguments are matched. Object pointers can differ because the original board uses different IDs. The original additions have 14,143 distinct encoded prefixes, the mixed additions 14,736. These are slots and can reuse base examples. Original and mixed arms respectively have 62,931 and 77,667 requests with ten earlier turns and over 100 public wires. The original data used to train epochs 1–4 are unchanged.

To check unmatched edge roles, take each many-valued reference slot in schemas/worlds/editor and use `seed('r'+JSON.stringify([type,key,'ref',ordinal]))` from browser/editor-encoder.mjs. All 38 unmatched role codes in the mixed additions map to `draw.layout order`, ordinals 0–37. Its learned forward and inverse messages remain zero with the inherited table. Order wires and their other features remain present. There are no unmatched role codes in the 14,736 original additions.

### Subscription pilots with 32 new turns each

[Per-turn review](results/continuations.csv) · [AGY as the assistant](https://github.com/ml-circuits-research/sop-llm-dataset/tree/930b34d3/dataset/assistant/simulated-conversation-human-continue-2-8-v1) · [Devin as the assistant](https://github.com/ml-circuits-research/sop-llm-dataset/tree/930b34d3/dataset/assistant/simulated-conversation-human-continue-2-9-v1). Both are train-only archives. Each inherits 11 committed turns. Generation alternates the other service as the user, with a different source session per run. The two rows of results cannot rank the services.

Run `PYTHONPATH="experiments/simulated_conversation:$PYTHONPATH" python -B "$W/continuation_audit.py"`. Check the archive manifests and replay every readable turn through the JavaScript transaction. For the three reader failures use the same prior state at its next appearance. Those positions are unavailable. The window includes the last choice to stop. State counts precede the current request and omit the public catalogue.

One qualitative review compared each committed sequence and its visible effect with the requested changes. P means plausible coverage, allowing small wording differences such as a preserved article in an unquoted name and either arrow direction for an unspecified connection. M marks missing or incorrect effects. U records uncertainty. The notes are editable in continuation_audit.py. Reader failures and rolled-back transactions are separate. Do not estimate general accuracy from two source conversations. Six plausible turns both fit and exceed the context thresholds. None of these new turns are part of the interrupted-dialogue study.

For the matched return study, wait for the completed PWorker record before computing the pairing. Run `python -B "$W/outcomes.py" dev --returns` with experiments/use_cases on PYTHONPATH. Reuse the frozen 540 development worlds by scoring each model with arms short-returns and mixed-returns using reference_panel.mjs in all eight shards, then run `reference_panel.py --returns` and `first_reference.py --returns`. Run `transfer_check.py MODEL --returns` for each architecture. Its admission report counts identical normalized current texts in the added training cohort, independently of the earlier multipart inputs. Freeze the decision from full development before `final_check.py MODEL ARM`, then `outcomes.py test --returns`. Keep both arms and the same session pairs for wins and regressions.

## Which role decision did the model see?

[Case coverage and effects](results/review-roles.csv) pairs the two development-selected role policies with the previous live pair, release `0603b0aac9ef98fc`. Each case has one row per policy, including cases with zero targets. Each split has its own denominator. A request may contribute to several cases. Empty percentages have zero denominator. The `*_before_ok` columns count previous live successes on these same IDs.

`base_requests`, text and world counts, `previous_10`, `world_over_100` and `both` refer to the 871,051 distinct row positions of the shared training corpus before weighting. They use public world wires only. A role observation about the current sentence adds no prior context. `presentations` counts exposure through the selected epoch, with the training weights and every repeated presentation. The audit reconstructs every minibatch index and compares each epoch's order digest with the saved optimizer run. The underlying training data contain zero contexts meeting both conditions. The [separate history trial](results/review-public.csv) counts its last continuation separately.

[toolVSS](results/roles-toolVSS.json) and [wireVSS](results/roles-wireVSS.json) report candidate, matched native control and previous live effects. The matched control isolates the observation experiment better. The live models used different continuations. Each interval resamples whole sessions at fixed training seed. The independent Sol cohort is scored separately, without resampling or editing its questions.

After the [role job](../role-observations/role-job.md), use the comparison environment and the same frozen coverage cache and `WORKDIR` as above.

```sh
export PYTHONPATH="experiments/role-observations:experiments/use_cases:$PYTHONPATH"
W=experiments/world_context
for m in toolVSS wireVSS
do
  python -B "$W/role_checkpoint.py" "$m"
done
python -B "$W/role_review.py" --counts
python -B "$W/role_review.py"
```

`role_checkpoint.py` reads the stable development selection and verifies the archived weights. Each reference session and prediction evolve separately. The paired 12-turn panel contributes 240 session verdicts outside the ordinary 28,972 requests. Supplement results have another 1,392 requests.

The role delivery starts from [nlu-demo at d17db75](https://github.com/ml-circuits-research/nlu-demo/tree/d17db75). The previous release stays available in the comparison menu. Promotion depends only on matched development IDs, with at least one percentage point overall, neither domain down and no previously solved source completely lost. The extra provider is loaded only for archives bound to its observation contract. The reader and the 66 operations are unchanged. The site contains no extra training examples or reference labels.

```sh
stage=$(python -B "$W/stage_roles.py")
node experiments/references/release-check.mjs "$stage"
cp "$stage/wireVSS.json" "$stage/receipt.json"
node experiments/references/release-check.mjs "$stage"
node ../nlu-demo/scripts/build.mjs "$stage/docs"
```

The two browser runs compare all calls, replies and refusals on the same 15 development groups to the JavaScript evaluator for each selected ZIP. They also load all 16 comparison entries, open and export sessions, check both main strategies and run the API UI with a local mock. The second receipt for this release was checked on byte-identical preview files after verifying both selected archive hashes.

For the separate Sol panel use the verified `PANEL` and `TAGS` paths from the transfer recipe. Run `python -B experiments/world_context/role_transfer.py toolVSS` and the same with `wireVSS`. One process verifies the original visible keys in each reference state before adding the candidate observations. It carries a separate copy of the autonomous state for every complete session. Both arms use identical 515 target IDs. Local per-turn files stay in `WORKDIR/transfer-roles-<mode>`, with only scores.json copied here as `results/transfer-roles-<mode>.json`.

## Recovering more than the first answer

[Published single and compound data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/c40754ac/dataset/assistant) uses PWorker writing and independent checking with AGY and Devin. Each writer receives earlier human turns and a two-part intent or a source message to rephrase. The checker receives the proposed wording too. Both are offline. Only the executor can bind target references and verify the answers. All prompts, provider IDs and digests are recorded. A peer vote is a filter for changed intent, not proof of human agreement.

Use the environment for the paired continuation, rVSS at soplang-nlu b063a72 and the existing 540-session drawing control. For training from the committed edition, restore the prefixes with return_contexts, then use language_bank. There is no need to recontact providers. These commands describe **new collection** with an empty working directory for each extension. The publisher writes a new module only. Use a separate checkout for regeneration. The generators deliberately refuse to overwrite evidence.

1. Build single prefixes with `node "$W/return_contexts.mjs" 0 1 1536`. For joint follow-ups, run `python -B "$W/joint_source.py"` then `node "$W/joint_states.mjs" 0 1`. These use separate development histories built only from development edits. Transcript data for generating the questions never enters the small models.
2. For each phase (write, then check) and actor (agy, devin-swe2), register a PWorker job for that actor and run `node "$W/return_language.mjs" "$actor" "$phase" "$JOB" 24` for singles, or use `26 --joint` for the two-part module. Each actor writes one half and checks the other half. Capture responses once. Outputs from another generation can differ.
3. Run `node "$W/return_verify.mjs" 0 48` and `python -B "$W/return_edition.py"` for [single results](results/return-language.csv). Run `node "$W/joint_verify.mjs" 0 52` and `python -B "$W/joint_edition.py"` for [compound results](results/joint-language.csv). Each verifier reads the source, restores the before-state, supplies the new syntax from soplang-nlu and executes each target in JavaScript. The final two findings must have both visible replies and sources. We retain unsuccessful attempts with reasons.
4. Run `node "$W/joint_eval.mjs" 0 1` and `python -B "$W/joint_report.py"` for the [published pair](results/joint-development.csv) at demo release ce85e76758bfaa5d. Use the pinned demo checkout when reproducing. Among 240 dev proposals, 216 were accepted before inference. Each starts at the reference state. Models must produce all their own calls. We count both expected (subject, field, value) findings delivered in visible replies. A separate strict column also requires identical displayed text and public after-state. This is a targeted development probe. It does not estimate whole conversation success. A match of normalized words means an overlap with this training overlay only.

## Matched continuation on joint requests

Use the existing mixed-return input banks and public language CSVs. No development text, future results or reference answers are used as features. Each additional training target is verified again in a newly restored JS transaction. Every pointer is checked at that decision. SOP readouts of state before and after execution must reproduce the published hashes. The original program is repeated in the control for each replaced two-part slot. Both arms see the same prior sessions, including the same single-question paraphrases. This tests exposure to the new intents and their wording together. It is not an ablation of syntax, a test of training from scratch or a gain from extra optimization steps.

```bash
python -B "$W/language_bank.py" --freeze
for i in {0..5}; do
  node "$W/language_pack.mjs" "$i" 6 > "$WORKDIR/language/bank-$i.jsonl"
done
python -B "$W/language_bank.py" 6
python -B "$W/language_trial.py" --cpu
```

The [CPU check](results/language-input.json) binds arrays and training order for the [PWorker job](../../workflows/jobs/wirevm-joint-language.md). The shared base is twice at epoch 4 for each model. We restore AdamW. We make 417 updates for 106,641 presentations including 79,679 with ten or more previous turns and over 100 state wires. Counted targets include STOP. The 680 replacements increase target decisions from 296,226 to 297,386. No published model or tool menu changes here.

Run the standard PWorker plan and submit commands with kind wirevm-joint-language. Score the two epoch-5 archives per model even when one loses to its parent. Preserve the epoch-4 comparator in the run summary. Use the same panel as the fixed public pair.

```bash
export PYTHONPATH="experiments/use_cases:$PYTHONPATH"
python -B "$W/outcomes.py" dev --language
for arm in single-language joint-language; do
  node "$W/joint_eval.mjs" 0 1 "$arm"
done
python -B "$W/joint_report.py" --paired
for m in toolVSS wireVSS; do
  python -B "$W/transfer_check.py" "$m" --language
done
```

## Drawing continuations awaiting execution checks

The current drawing collection is **proposals only**. It contributes zero training or score rows. `node "$W/board_followups.mjs"` reads the saved prefixes used above and writes an immutable intent inventory. The first 1,536 stems have train provenance from 128 drawing histories. The final 240 use development-only edits. Each of 12 families has 128 train and 20 dev intents. They cover named nodes, repeated shapes, connecting a new node, styling a link, colouring a pair, changing shape and colour, swapping, renaming and recolouring, a new named shape, naming a copy, two sequential arrows and layouts. The 1,776 prior-state fingerprints are distinct. Prefixes overlap the language experiments. They are not new independent conversations.

AGY and Devin alternate drafting and checking intended commands, in batches of 16 with `return_language.mjs "$actor" "$phase" "$JOB" 56 --board` through PWorker. Each provider receives the intent and relevant labels only. Preserve responses and the cache under WORKDIR/board-language. Reuse completed batches, including proposals declined by the peer. Before admission we still need fresh reader syntax, executable target calls, full after-state and collateral change checks, and separated export to the dataset repo. Do not treat peer approval alone as verified execution.
