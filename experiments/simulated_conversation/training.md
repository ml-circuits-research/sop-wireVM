# Training from simulation turns

## Open dialogue and SODA editions

On 18 December the owner approved using committed teacher decisions after independent replay for open dialogue and SODA. Each request carries its actual prior world, the current reading, successful calls and observed results. An unfinished conversation can supply valid turns. Failed steps provide no targets. Identical visible histories with incompatible targets are checked by the importer. The executor confirms transitions. It cannot certify the intent behind a request.

Use a fresh directory for each edition. The following command cannot load a reviewed cohort or an evaluation panel.

```bash
source experiments/diagram_dialogue/env.sh
export PYTHONPATH=experiments/references:experiments/compare:experiments/editor:experiments/augmentation:experiments/augmentation/transfer:$PYTHONPATH
python -B experiments/augmentation/freeze.py --executor-only --out "$DR/references-round/augmentation/open-example" simulated-conversation-human-open-0-v1
```

The manifest binds each source to its design, training purpose, seed and acceptance rule. Keep the resulting training manifest separate from the earlier 774 reviewed requests. Use independent evaluation sessions with real reviews for transfer.

## Reviewed editions

The input is a separate SimulatedConversation edition and independent offline judgements.
The output contains approved target programs and the context turns required to replay them.
This command does not train, call a provider, change an edition or add rows to development or test.

## Reproduce from the WireVM root

```bash
set -eo pipefail
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
D=experiments/simulated_conversation
M=../sop-llm-dataset/dataset/assistant/simulated-conversation-human-terra-sol-v1
OUT="$(realpath "$DR")/simulated-training"
mkdir -p "$OUT"
python -B "$D/curate_test.py" -v
python -B "$D/curate.py" --module "$M" --audit-only --report "$OUT/replay.json"
```

Audit mode emits zero training rows. The JS integration test uses in-memory placeholder judgements and discards the encoded output. It requires the human Terra and assistant Sol pilot in the separate dataset checkout.

For reviewed data set `LABELS` to a CSV or CSV.gz file and `JUDGE` to the required independent model ID. Keep these files and the output outside the source edition.

```bash
python -B "$D/curate.py" --module "$M" --verdicts "$LABELS" --judge "$JUDGE" \
  --report "$OUT/selection.json" > "$OUT/groups.jsonl"
node experiments/compare/encode.mjs typed < "$OUT/groups.jsonl" > "$OUT/encoded.jsonl"
```

Repeat `--module`, `--verdicts` and `--judge` as needed. Review files must refer to the selected sessions. Every required judge must cover every committed turn. Judges must differ from the actors in the session. A model ID check cannot establish independence on its own. Record the review prompt and provenance separately. Use [the two-stage review](REVIEW.md) to check each decision against what is visible without the transcript, error feedback or desired outcome.

## Judgement contract

The UTF-8 header is `session,turn,judge,verdict,reason`. Additional columns are ignored. Use the original session ID and zero-based turn from the edition, the independent judge ID, one verdict below and a short nonempty reason. Duplicate reviews by the same judge fail the import.

| Verdict | Requirement | Training effect |
|---|---|---|
| `accept` | All executed actions, arguments, effects and reply fit the human request. An alternative must be justified by the public input alone. | Every supplied judge must agree to expose that program as a target. |
| `context` | The committed world is correct and safe to keep. The reply may be partial or a choice may depend on unavailable information. | Recreate the world through the executor. No supervised decisions. |
| `error-context` | A reviewed local error in a training conversation. The next inputs remain public and independently interpretable. | Replay the mistake with zero targets. Withhold every subsequent decision unless explicitly cleared on that actual state in `step_reviews.csv`. |
| `reject` | Unsafe state, role reversal, leaked answer, unrelated edit or unreliable evidence. | Exclude the committed turn and its dependent suffix. Missing required reviews do the same. |

A reader failure or rollback has no state effect. Exclude all its attempts and keep evaluating later turns on the unchanged world. A refusal inside a repaired transaction has no target. The successful actions must still be justified independently. Exact replay alone cannot decide whether a human would find a response appropriate. In particular the executor cannot detect that a simulated human gave away a hidden answer or started speaking as the assistant.

## Causal checks

* Verify every manifest part, its uncompressed hash, row count, catalogue, stamps and protocol. Re-read the current utterance with the stamped rVSS model on CPU. Reject stale syntax.
* Start each session from a blank world. Replay the recorded attempts through the typed JS transaction with a local tape. Check the prompt digests, each public prefix, refusal, result, response and durable world. The saved snapshots are comparators only.
* Replay each committed program again from the regenerated parent with only the current request, typed public world and prior successful steps in that request. Validate every pointer against the visible domain before its result exists. Require identical publications and final state. Verify the private goal after the last turn.
* Exclude sessions with reserved concepts or reserved editor texts. For the approved candidates across the selected modules, group decisions by the complete numeric feature prefix and pointer types seen by the typed encoder. If an identical input has differing action or pointer labels, keep the affected programs only for context. This conservative rule does not imply either plan is incorrect. The comparison covers the selected simulation stream only.
* Retain whole safe prefixes, reindexing committed turns after rollbacks. Omit groups with zero targets. Never truncate overlength input. The report maps original turns to committed indices and records suppressed steps, reasons, source hashes and a SHA-256 of the exact stream.

## Controlled integration

Each output line is a one-session batch for the existing typed encoder. It contains the current request, syntax, verified SOP program and expected response for replay checks, plus bookkeeping fields. The encoder reconstructs all worlds, emits no targets for context rows, and receives no private goal, prior conversation, attempts or snapshots. Check that the sum of encoded `lens` counts matches `totals.target` and the total number of `gold` entries equals `totals.target_decisions_with_stop`.

Keep the original training cache and comparison signatures intact. Encode the separate `simulated/train` stream, remapping each batch's local symbol bank and decision offsets when packing it. A training-only module would get zero weight from the original development-frequency formula. For a causal comparison, reserve the same update positions in both arms and fill them either with ordinary training samples or with reviewed simulation targets. Keep the same menus, seeds, data order elsewhere, development selection and evaluation sets. Record the actual number of simulated decisions and repetitions. Never use the review judgements or final objectives as policy features.

## Optional paid second opinion

Use a different actor from both session participants. Register the corresponding upstream with pworker for `review:wirevm-simulation` first. Use the same external cache on resume. Every call sees just one committed request, the public context, the executed program, returned observations, the resulting world and the actual reply. It never sees the desired outcome or the next request.

```bash
python -B "$D/judgment.py" --module "$M" --out "$VOTES" --cache "$OUT/judge-cache" \
  --actor "$PROVIDER:$UPSTREAM:$MODEL" --paid --job "$JOB"
```

A failed request or invalid vote halts publication. Missing reviews cannot admit a target. A direct independent inspection can supply a separate review file with its own identifier and method.

Deduplication uses the actual initial model input fingerprint. On identical inputs require the same independently approved final snapshot and answer, then choose the shortest program with serialized SOP as the deterministic tie-break and source, session and turn for exact duplicates. Retain other safe actions only to reconstruct their sessions. Incompatible results or later conflicting labels at any observation cannot supervise either choice. The check is intentionally conservative when identical drawings differ in history. Historical loops of a rejected action at the same prefix also become context only.

## Review while generation continues

After every session in a given range has a result, use the immutable external run directory as `P` and one fresh external directory per packet. The interval is one-based and inclusive. The packet replays each retained session in the shared executor. Incomplete training sessions have their own review pool below.

```bash
python -B "$D/packets.py" prepare "$P" 1 10 "$PACKETS/first"
```

Read `requests.jsonl` before opening `effects.jsonl`. Record expected effects before seeing the actual calls. Each packet excludes provider names, prompts, private goals, future target values and generated policy scores. For every committed turn write `verdicts.csv` with the header defined above and judge `codex-review`. In a transfer edition also mark the categories actually observed, as specified by [the transfer protocol](../augmentation/transfer/README.md). A completed private objective does not justify an incomplete response.

After the final export, join all packets against the source CSVs and require exact coverage before using any provisional reviews.

```bash
python -B "$D/packets.py" verify "$MODULE" "$PACKETS"/* --with-votes
```

The check rejects overlaps, missing turns, changes to the public request or outcome, and missing or surplus votes. Never train from a packet. Freeze only the final reviewed editions in the dataset repository. For the held-out user use `freeze.py --evaluation`.

## Offline packets

When the last session has finished, export the immutable module first. Verify each packet against the episode, turn number, visible input and recorded effects in that edition. Seal the independent votes only once.

```bash
key=terra-actor-board
module=../sop-llm-dataset/dataset/assistant/simulated-conversation-human-$key-v1
python -B experiments/simulated_conversation/seal_reviews.py "$module" "$R"/review-packets/"$key"/* --date 2026-12-18
```

The archive under `simulated-reviews-v1` binds the uncompressed vote digest to the source manifest. Only committed requests receive votes. For transfer editions every committed turn also needs one or more independent categories before policy evaluation. A reference requires an anaphoric link. A correction revises a fact. A return resumes a topic after an intervening topic. Multipart requests include multiple facts, edits or questions. Use other alone when none apply.

The human sees a board change, so a short truthful confirmation may suffice. A write can acknowledge the last fact if the executor stored every requested fact and the speaker did not request a readback. A question about multiple facts needs all the answers. Incomplete replies can provide safe context for a later request. An unsupported change makes the turn ineligible and the dependent prefix unsafe.

## Correct actions before an unfinished objective

A goal is an audit of a whole session. A supervised example is a justified next
decision given public wires. Review committed turns independently, including ones
which precede a missed objective. From an existing training run with the observed
or board design, export its disjoint unfinished partition with the following command.

```bash
node "$D/export.mjs" --root "$P" --out "$OUT_UNFINISHED" --unfinished
python -B "$D/packets.py" prepare "$P" 1 "$COUNT" "$REVIEW" --unfinished
```

Choose a new module name and review directory. Neither calibration nor transfer
editions may use this path. Retain only sessions with at least one commit. The
common executor must reconstruct the original outstanding predicates, every
step's public input and output, every full saved world, rejected action and reply.
The reviewer sees the current request and public state first, then checks the
committed program against the intention. A safe but incomplete update is context.
An unjustified write excludes itself and subsequent dependent turns. Independent
later questions can still be useful after a safe omission if fully answerable
from the actual, partial world. Never teach the model a rejected attempt or
provide a private goal to a reviewer. Accounting covers the original run once.


## Supervision inside a request

A long dialogue is a source of realistic worlds. A training target is one operation with
its arguments, or the end of the current request. The simulated user's DONE message
never becomes a policy target. A complete accepted turn teaches all its committed calls
and STOP. A safe incomplete turn can supply a subset of them.

Store optional `step_reviews.csv` beside the primary vote archive. Use one row per
reviewed turn with columns `session,turn,judge,calls,program,manifest,reason,stop`.
Turn numbers start at zero. Calls are increasing, space-separated, one-based
indices into the original committed program, after removing rejected attempts.
The program must match the original exactly. The manifest column is the SHA-256
of the original source manifest. The reviewer must be a required independent
judge with a context vote for that turn. After an error-context turn an
accept vote also requires a step review. Explicitly list every later call
whose inputs and effect do not rely on the false assertion. Include STOP
only when the request was answered. For instance, the wrong goal of a
picnic can remain in the simulated world while a later correction to a
separate course is learned. Suppress any answer relying on the false
claim. Use reject for goal exposure or when independence is uncertain. Write `yes` or `no` separately for STOP.
An earlier unrelated but safe action can be omitted while retaining later useful
decisions. A receipt, social reply or field name alone does not establish correctness.

Pass `--step-reviews FILE` to curate.py for these optional annotations. freeze.py
locates them in the matching training review directory. All original actions and
returns are replayed to reconstruct the actual causal input. Only the reviewed
positions contribute to loss. Rejections, rollbacks, unsafe commits and missing
reviews remain protected. This selection is unavailable on the transfer split.
See [a real counterexample and both valid write orders](peer.md).

### Open conversations with persistent facts

For a fresh SODA training shard, add `--memory` to `run.mjs --design open` and give the user room for a longer exchange with `--limit 24`. The optional instruction asks only the simulated human to develop a personal story alongside a changing drawing, interrupt it and return to earlier details. It imposes no command sequence or final objective. The teacher has the same menu and current world as before. It sees neither the private instruction nor earlier messages. The edition records the option and both prompt digests. Replays of earlier editions keep their original digests.

After export and independent replay, count facts, people, simultaneous diagram and fact state, and open questions before the first decision with [context_depth.py](../augmentation/context_depth.py). Length by itself cannot establish memory use. Keep the failed attempts for diagnosing missing observations or tools.

The optional `--protocol sop-result-teacher-memory` leaves inputs and tools unchanged and asks the teacher to preserve clearly stated personal facts while carrying out edits. Compare it with `sop-result-teacher-stop` under the same actor instruction. Each explicitly names its version in the archive. The default API chat, transfer sessions and historical replays retain their own instructions.

### Continuing an earlier open edition

Use `--design open --seed continue-2-0 --protocol sop-result-teacher-memory` with a dedicated root to continue from open-2 starting at offset zero. Assign disjoint offsets to actors. Pick a fresh module name per shard and offset. Use the same export and executor-only admission as for an open exchange. Keep the parent edition alongside the new module. The parent loader filters reserved requests and concepts, checks provenance, and prefers existing projects with many entities and at least ten committed exchanges. It replays every accepted turn from scratch before asking for new ones. The human sees the previous committed messages and drawing. A new question begins with the same SOP world that the earlier session ended with. Only the additional requests supply new training targets.

Verify with `node --test experiments/simulated_conversation/continuation.test.mjs` with the parent edition in the sibling dataset checkout. The test checks the exact state transition through a real session, a proposal on the resulting board, serialization, archive replay, refusal of tampered history and the absence of earlier transcript text in the teacher input.
