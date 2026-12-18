# Cross-review of simulated turns

agy and Devin each simulated an English-speaking human with a private objective, then reviewed the other human's sessions independently.
Two reviewers agreed on 38 of 40 commits. Seven additional requests rolled back.
Keep each verdict as an observation. Resolve disagreements from current-turn evidence before selecting supervision.

## Procedure

Use the environment from [the simulator guide](README.md) with the main WireVM working directory. The two routes for human messages are `openai:agy:gemini-4-hydrogen-medium` and `openai:devin-swe2:swe-2-medium`. The transport speaks pworker's OpenAI-compatible protocol. The actual upstream is in each edition. Register distinct external jobs with purpose `review:wirevm-simulation`. Set `WRITER` to agy or devin, `HUMAN` to its route, `PEER` to the other route, and the job variables to registered IDs. Run one writer per directory. Reuse it for a retry.

```bash
seed="partner-$WRITER-observed-terra"
P="$R/simulated-human-$seed"
O="$R/peer/$seed"
node "$D/run.mjs" --paid --job "$JOB" --root "$P" --design observed --seed "$seed" \
  --sessions 4 --parallel 2 --limit 12 --protocol sop-result --human "$HUMAN" --assistant openai:openai-terra:gpt-6.1-terra
node "$D/peer.mjs" --paid --job "$REVIEW_JOB" --root "$P" --out "$O" --actor "$PEER" --start 1 --end 4
```

Each objective is generated independently. For the broader collection, replace the suffix terra in the seed with opus, set the assistant to `anthropic:anthropic-opus:claude-opus-5-5`, and run 20 sessions per writer. These are fresh draws. They cannot establish a head-to-head win. The jobs permit disjoint session ranges for reviewing completed records before the full edition exists. After the initial cross-check, limit duplicate reviews to disputed effects. The simulator already checks every transition locally.

The actor gets the visible drawing, delivered replies and their own messages. Every assistant choice runs in the same 66-operation transaction as the editor. A full replay checks the reader, inputs, every offered wire, intermediate results, refusal behavior and the saved world. On committed turns the reviewer first infers expected effects from just the current request and public wires. A second call checks the committed actions, results, final state and reply. There is no private goal or later turn in either prompt. The independent primary reviewer also reads requests before effects. Each review is kept separately. No wire, judgement or repair is synthesized in the encoder.

After exporting and sealing the primary review for each partition as described in [training.md](training.md), run these offline checks. Set MODULE to its full edition name, including the unfinished suffix where applicable.

```bash
DATA=../sop-llm-dataset/dataset/assistant
python -B "$D/peer_review.py" "$DATA/$MODULE" "$O" "$DATA/simulated-peer-reviews-v1/$MODULE" --date 2026-12-18
node "$D/intent-control.mjs"
node --test "$D/peer.test.mjs"
python -B "$D/test_judgment.py"
```

## Results of the first eight sessions

The 47 requests had 172 decisions. Replay reproduced all of them, including 41 refused steps, 4 provisional calls later rolled back, and 7 transactions without a commit. Of the 40 commits, the primary reviewer approved 32, retained 7 as context and rejected 1. Nine approved turns came from sessions with unmet objectives. The selected programs contain 107 decisions including STOP. In 12 approved turns the external assistant had first made an error. Their confirmed programs replay cleanly without the rejected choices or the hidden feedback.

The primary reviewer and the opposite actor agreed on 31 accepts, 6 context and one reject. This is agreement on this small, related sample. It cannot certify the true error rate. Adjudication of both differences follows.

* `d7c03a86d1d2890f308c66e2`, turn 1. “It’s pink.” The only referenced book was a dialog entity named Owen. The board had no nodes. agy incorrectly required recolouring a drawing. Keep the primary acceptance. Replay confirms the colour and the unchanged board.
* `00ddb651f671e8fb73b5d2e8`, turn 0. The unsolicited reply about enjoyment missed both the day and destination. agy rejected it. The primary judgement kept context because no false persistent fact was written. Neither authorizes training on the reply. Keep context for faithful replay.

At `fdde1aea1f95a217e1b1d190`, turn 0 the original recorded Oslo but omitted Saturday. The input contains literal.Saturday and a sourced indication for field.time. The first two actions are useful. The STOP is premature. The offline control reuses the real reading and compares two possible completions. The two writes in either order leave the same active claims with distinct serialized histories and final acknowledgements. We do not require a particular ordering to count the facts as correct. A separate step review selects the first two calls and masks the premature STOP. The original replay and primary vote are unchanged. This supplies two additional decisions, 109 total for training. None of these diagnostic continuations is a training label.
