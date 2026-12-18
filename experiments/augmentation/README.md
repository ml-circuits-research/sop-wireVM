# Matched training with reviewed conversations

Measure what the simulated requests add to each of the two small policies.
Both arms continue from the same selected two-pass model and its AdamW state.
The full autonomous development set determines whether an improvement survives another pass.

## Decision recorded before running

Each policy starts from the checkpoint selected by total autonomous development successes in the two-pass reference round. The newer graph is fixed across arms. The public site uses a separate deployment rule. Neither policy gets dialogue history or private outcomes. Original training, reader, menu and evaluation data remain intact.

All matched pilot objectives, including the Terra-user Sol-teacher replication of the original five goals, are calibration only. Use fresh goal draws for training. The two historical batches in the command below produced 147 reviewed requests after re-execution. The final edition is identified by its own input manifest.

Take the same next epoch of the original run and uniformly sample distinct replacement slots before either fit. The control gets the original rows in those slots. The other arm receives independent shuffles of the reviewed requests. The exposure per simulated row equals the average exposure per training row in the four existing supplemental modules. This inherits the scale used for the other small modules, since there is no simulated development split. Repeat counts convey exposure only. No additional optimization steps are granted. Record the actual number of decisions because programs can have different lengths.

Both arms use the same batch boundaries. Inside a batch with replacements, compute two gradients weighted by the number of decisions, then clip once and perform one AdamW update. Keep the original cosine schedule and optimizer clock. Exact reproduction of the original unsplit run is not assumed. Freeze both neutral embedding rows for roles absent from the original graph vocabulary. Report their occurrences to identify information the model cannot use. New roles never borrow an unrelated index.

For each arm preserve the starting point and the first full continuation, then continue while autonomous development successes increase. At matched epochs compare both arms, even on a regression. Compare the selected models separately. Freeze the data before training and keep the ordinary test and the fresh confirmation panel out of all decisions. Short pilot curves cannot establish a small causal effect across random seeds.

## Reproduction

First complete the reference round for `twice` and prepare the input repository at the specified data revision. Use [the selection checks](../simulated_conversation/training.md) and [bank tests](BANK.md).

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/references:experiments/compare:experiments/editor:$PYTHONPATH"
export WIREVM_READER=rvss R="$(realpath "$DR")/references-round"
export PWORKER_HOME="$(realpath ../.pworker-home)"
D=experiments/augmentation
CUDA_VISIBLE_DEVICES='' python -B "$D/test_paired.py"
CUDA_VISIBLE_DEVICES='' python -B "$D/freeze.py" --out "$R/augmentation/terra-pilot" \
  simulated-conversation-human-terra-{replication,variety}-v1
node ../external/Ploinky-Worker/bin/pworker.mjs gpu-job plan --kinds "$PWD/workflows/jobs" \
  --kind wirevm-augmentation --name wirevm-augmented-terra --param "root=$PWD" \
  --param "venv=$VIRTUAL_ENV" --param edition=terra-pilot
```

Inspect `inputs.json` and the pworker plan. Change `plan` to `submit` to queue one exclusive job after the two-pass round. Reuse the same inputs and job on interruption. The checkpoint signatures and stream hashes must agree. Scratch files stay under the external run directory. The signed public source and the turn reviews live separately in sop-llm-dataset.

## Reviewed steps · 18 December 2026

The first matched continuation uses the full set below. It includes training sessions from Terra, agy and Devin as users. Sol and the new transfer objectives are reserved for the separate [transfer check](transfer/README.md). Sol can be an assistant in training. All previous controls, exposure and stopping rules above apply. The teaching signal consists of allowed individual calls and their arguments, plus a separate decision to end the current request when justified. A partially useful request occupies one replacement slot. A later error in the conversation cannot invalidate an earlier good example. The simulator's private end condition has no loss term.

The two source partitions from an actor run share one cost ledger. Their sets of sessions are disjoint. The unfinished partition includes sessions with at least one committed turn. The selection process replays the public state, rejects contradictory targets for identical observations and keeps only actionable labels. It does not require a final perfect session.

```bash
CUDA_VISIBLE_DEVICES='' python -B "$D/freeze.py" --out "$R/augmentation/reviewed-steps" \
  simulated-conversation-human-terra-{replication,variety,actor-board{,-unfinished},actor-conversation{,-unfinished}}-v1 \
  simulated-conversation-human-partner-{agy,devin}-observed-{terra,opus}{,-unfinished}-v1
node ../external/Ploinky-Worker/bin/pworker.mjs gpu-job plan --kinds "$PWD/workflows/jobs" \
  --kind wirevm-augmentation --name wirevm-augmented-steps --param "root=$PWD" \
  --param "venv=$VIRTUAL_ENV" --param edition=reviewed-steps
```

## Open session coverage before training

The [first open cohort](results/open-first-mix.json) combines the two open training editions and the recorded first-speaker stream at dataset revision `540ad3b1`. No owner conversation is an input. Use the environment in the reproduction section and set `PYTHONPATH` to include the repository root and experiments/compare, experiments/editor and experiments/references.

```bash
D=experiments/augmentation
OPEN="$R/augmentation/open-first"
CUDA_VISIBLE_DEVICES='' python -B "$D/freeze.py" --executor-only --out "$OPEN" simulated-conversation-human-{open-0,open-1,speaker-stream}-v1
python -B "$D/sequence_mix.py" "$OPEN"
```

A session length here counts only supervised requests. Each form is the complete ordered list of operation names for one request. Pairs are adjacent supervised requests within one session and can have intervening context. A switch means one list has a drawing operation and the other has none. This comparison counts distinct forms, not unique effects or correct interpretations. Replaying a transition cannot prove that the teacher understood the user.

## How much state reaches training

Use the environment above. Recreate the open-first input with the three training editions recorded in [the active plan](../../PLAN.md). The four order digests in the selected archive log must match before counting presentations.

```bash
CUDA_VISIBLE_DEVICES='' python -B experiments/augmentation/context_depth.py "$R/augmentation/open-first" > "$R/context-depth.json"
```

[Counts](results/context-depth.json) refer to the original training arrays and, separately, the additional complete turns. For each row we locate the current user turn, verify the first decision position, and count only the state visible before it. Session roles are stored among input markers and counted with state here. The fixed catalogue and decision markers are excluded. The remaining input count includes syntax, the user envelope, literals, and derived observations. Execution counts include calls and outputs. Occurrences count one wire once per row, even if several later decisions see it.

First means the session clock is zero. A prepopulated board can already have objects. A claim means an active dialog.claim is visible. For an unambiguous lower bound on memory retrieval, follow the actual pointer from tool.dialog-report to a known dialog.finding and compare its source clock with the current clock. The lag histogram starts at one prior committed turn and counts each request once, using its oldest reported fact. Corrections, pronoun resolution, unknown answers, drawing operations and other uses of memory can occur without such a report. Merely having a fact in view does not demonstrate using it.

The drawing and other rows are grouped by the first supervised operation, independently of evaluation labels. Presentations include repeats across four passes in the published wireVSS. Use only fully supervised replay groups for the extra counts.
