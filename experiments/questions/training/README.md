# Persistent questions in the expanded editor

The CPU pilot replayed 720 synthetic sessions with rVSS and reference calls through the 95-operation executor.
All 3,720 turns passed the outcome checks and a second replay from the archived data. Four negative controls passed.
Use the 2,976 training turns for coverage of the nine operations. This pilot contains no policy predictions or owner messages.

## Reproduction

From the repository root, with the local CPU reader, current SQLite build and Python environment installed, run

```sh
source experiments/diagram_dialogue/env.sh
export CUDA_VISIBLE_DEVICES="" MKL_NUM_THREADS=1 SOP_NLU_RVSS_DEVICE=cpu
R="$(realpath "$DR")/references-round"
P="$R/expanded/questions-training"
Q=experiments/questions/training
nice -n 15 python3 -B "$Q/generate.py" "$P" --seed 731 --train-per-form 4 --eval-per-form 1
nice -n 15 python3 -B "$Q/generate.py" "$P" --verify
nice -n 15 node --test "$Q/tests/effects.test.mjs"
```

Generation requires a fresh destination. Use the command with `--verify` to verify an existing archive. Verification checks source and shard hashes, reader identity, the menu and schema, then replays the actual archived SOP readings through the executor. It regenerates the proposed texts and programs for comparison. It validates the stored readings using soplang-nlu, repeating the reader prediction only for diagnostics. The data-generation pass caches identical readings in memory.

## Inputs and guards

- [Scenarios](scenarios.csv) list the relevant steps before and after a pause. Every family is attempted with zero through three intervening requests, each of which repaints a different node outside the targets. The node may be an eligible alternative for a missing endpoint. Its label and identity stay live. Additional requests can intervene between the opening and closing of an older question.
- [Forms](forms.csv) supplies two training variants and one variant each for development and test, per step. [People](people.csv) supplies fictional assignments of first names and cities. Boards use the same [label partitions](../../bulk/training/labels.csv) as the bulk corpus and the shared editor palette. A session starts with seven, eight or eleven nodes. The episode seed includes the split, family, wording column, pause length and replicate. Formulations, first names, cities and node labels stay disjoint across splits. Operations and colours can recur. Normalized templates, normalized filled texts and values are checked separately. The earlier evaluation [cases](../cases.mjs) are read only by an exclusion check against complete normalized requests. There is no transcript input.
- [Plans](plans.mjs) supplies private reference calls. [The worker](worker.mjs) runs them one at a time using the same checks as the application, including the gate for current value evidence. The executor sees the current reading, current text, public world and preceding results. The worker checks that refused deletions preserve the prior world, explicit confirmation without host approval fails, and a stale offer is absent from the available pointers and cannot resume.
- [Postconditions](effects.mjs) inspect the independently specified action and reopened world. They verify the exact prior and new claims, participants, surviving objects, directed links, selection order and committed recipients of each deletion. They check question authors, creation and closure turns, held parameters, alternatives, unchanged sibling questions and closure of the right issue. They check delivered replies through the common UI projection, including the **two** separate known values when the user asks for both. The verifier allows short board acknowledgements when the edit is visible. For a missing fact it requires an unknown finding and an open question. This does not establish semantic coverage of arbitrary user utterances.
- The [negative controls](tests/effects.test.mjs) hold the reader, actual session and programs fixed. Altering the expected endpoint, chosen person, second answer, fact value or edited node must cause rejection.

## Archive contract

`edition.json` records the source and runtime fingerprints, offer and refusal counts, retained families and tool counts. `manifest.csv` carries SHA-256 of each uncompressed shard. The separate module uses `source=questions-generated-v1` and the [bulk](../../bulk/training/README.md) row format. A single failed step excludes its whole episode from the target set, with its failing state and proposed call retained under `diagnostics/`. Admission requires all steps and no open question at the end of these scenarios. The diagnostic folder is never a source of targets.

Replay `data/{train,dev,test}/` by session and increasing zero-based turn, starting with the first row's `initial_world`. Restore the world, run the current reading and calls, authorize only the exact `approved_ids`, then check the before and after digests. The `expected` field is the final executor receipt as in bulk. The full user-visible replies are rebuilt from all committed result wires. Use only train rows for supervision. Keep the other two splits separate from the independent evaluation cases. No model should receive future fields, previous messages, acceptance checks or the answers to earlier questions as an extra input.

## Verified coverage

| Metric | Train | Dev | Test |
|---|---:|---:|---:|
| Admitted / proposed sessions | 576 / 576 | 72 / 72 | 72 / 72 |
| Admitted / proposed turns | 2976 / 2976 | 372 / 372 | 372 / 372 |
| Distinct normalized request texts | 1208 | 213 | 218 |
| Distinct operation sequences per turn | 18 | 18 | 18 |
| Sessions with two open questions | 256 | 32 | 32 |
| Resolutions after at least one intervening turn | 560 | 70 | 70 |
| Delivered response lines | 3072 | 384 | 384 |
| Turns delivering multiple lines | 96 | 12 | 12 |
| Turns starting with a fact and a board | 784 | 98 | 98 |
| At least ten earlier user turns | 144 | 18 | 18 |
| Over 100 prior visible wires | 0 | 0 | 0 |
| Both prior conditions / admitted turns | 0 / 2976 | 0 / 372 | 0 / 372 |
| Distinct sessions with both conditions | 0 | 0 | 0 |
| Maximum prior visible wires | 51 | 51 | 51 |
| Maximum encoder positions | 87 | 88 | 87 |

| Unrelated edits per admitted session | Train | Dev | Test |
|---|---:|---:|---:|
| 0 | 144 | 18 | 18 |
| 1 | 144 | 18 | 18 |
| 2 | 144 | 18 | 18 |
| 3 | 144 | 18 | 18 |

Each of the 18 families contributed 32 training sessions and four each in development and test. The grouping below counts whole sessions once. Additional effects inside the mixed sessions also contribute to the operation totals.

| Session families | Train | Dev | Test |
|---|---:|---:|---:|
| Missing destination or origin | 64 | 8 | 8 |
| Two pending fields, older or newer one answered first | 64 | 8 | 8 |
| Open arrow plus city, or two pending arrows | 64 | 8 | 8 |
| Candidate removed while a different question survives | 32 | 4 | 4 |
| Candidate renamed, original offer invalidated | 32 | 4 | 4 |
| Removal approved or cancelled | 64 | 8 | 8 |
| Older removal cancelled while the name question stays open | 32 | 4 | 4 |
| Unknown user question followed by an answer and later recall | 32 | 4 | 4 |
| Clarify the first or second of two people with the same role | 64 | 8 | 8 |
| Recall selected nodes or link them in the original order | 64 | 8 | 8 |
| Mixed sessions with 13–16 turns | 32 | 4 | 4 |
| Two questions together and two delivered values together | 32 | 4 | 4 |

| Actual operation calls | Train | Dev | Test |
|---|---:|---:|---:|
| `tool.question-ask` | 352 | 44 | 44 |
| `tool.question-cancel` | 128 | 16 | 16 |
| `tool.question-confirm` | 32 | 4 | 4 |
| `tool.question-link` | 256 | 32 | 32 |
| `tool.question-permission` | 128 | 16 | 16 |
| `tool.question-pick` | 288 | 36 | 36 |
| `tool.question-resume` | 352 | 44 | 44 |
| `tool.question-user` | 256 | 32 | 32 |
| `tool.session-selection` | 64 | 8 | 8 |

Counts are based on offered actions that passed every check. A call count can exceed the number of sessions. A delivered line can be a question, an answer, a selection receipt or a visible board confirmation. The measure for earlier wires includes the editor context, committed roles and open question projection at entry. It excludes constants, the current reading, current evidence, future results, closed offers and stored undo frames. Selection recall alone is not counted as question resolution.

The SHA-256 of the uncompressed shard manifest is `ad34a4f4dd9e11b19473a7af0f92e4045b2099ebf7df26e8fb2c218d96e9edb7`.

Generation took 141.3 seconds on the local CPU. Verification from the five compressed shards took 18.6 seconds and reproduced the manifest and report. The training split includes 32 requests for two independent questions and 32 subsequent requests for two known values together. Another 32 multi-line responses combine a selection receipt and a single arrow edit. No scenario corrects a previously recorded personal claim. The 144 training requests with at least ten earlier turns are not evidence for a world exceeding 100 visible wires.
