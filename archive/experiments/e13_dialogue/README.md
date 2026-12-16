# E13 · Conversation history and reply diversity

We audited the public model’s training distribution and repeated answers across turns.<br>
Ten responses account for 53.17% of all final-stage assistant turns.<br>
Evaluate repeated turns in context and increase the variety of training replies.

The public E12 model's specialized data include 25,201 assistant turns but only 25 distinct
responses and 44 distinct target circuits. Of 17,316 conversations, 9,431 have one exchange
and 7,885 have two. Ten frequent replies account for 53.17% of all assistant turns. This
[distribution](diversity.json) is specific to the final training stage. The earlier pure-10
pretraining covered 25,795,125 wire occurrences. See [E11](../e11_scale/README.md).

## What repeats

On a private twelve-turn session, the original browser repeated completed sentences within
four answers, first before any history truncation. The repeated words were already present in
separate copies of the predicted circuit. The unbinder reported zero changed proposals.
A replay resetting before each message had no internal repetitions but still gave irrelevant
answers. The context can amplify errors and also carries information needed for follow-ups.
These observations do not establish that any individual reader or decoder is generally correct.

The browser now shortens context at exchange boundaries. It stops before committing a duplicate
sentence and rolls back both the partial circuit and the transformer cache. It reports prior
exchange count and sentence reuse across turns. An experimental retry using one or zero prior
exchanges produced unrelated alternatives and was dropped. The [long-session test](history.mjs)
checks the [reset and rollback behavior](history.json) on independent public inputs. The
[private replay summary](replay-counts.json) stores counts alone. Adjacent counts fully identical
consecutive answers after normalization. Internal counts turns containing duplicated sentences.

## Measurement

[Cases](cases.csv) were fixed before generating the practice modules. There are 16 three-exchange
social sessions, six acknowledgments and 16 explicit single-value requests. [Review](review.py)
separates plausibility in context from literal compliance. Natural, awkward and wrong are
subjective, unblinded judgments by one reviewer. We give credit for sensible alternatives.
One-value requests ignore case and punctuation but reject additional words. Each review row
stores a digest of the prompt and actual reply. [Results](results.json) verify these digests.
A separate [paired probe](contrast.csv) changes the final utterance after reproducing the same
history. Different replies may both be wrong. This probe was designed after inspection of
failure modes. Neither development panel establishes general performance.

We hold the reader inputs, 12.9M parameter pure VSA predictor architecture, decodeNL, quantization
and original greedy policy fixed when comparing training. Each run starts from pure-10. No
retrieval, pretrained text encoder, assistant tool, or scripted response is used at inference.
The practice [audit](audit-values.json) and [continuity audit](audit-continuity.json) check for
verbatim overlap with the 70 prompts after normalization. The topics informed practice design.
Pretraining overlap and paraphrases remain possible. A previous assistant output is generated
freely during evaluation. Training supplies the recorded target as context for the next step.

The two value runs add 7,913 conversations to E12. Frequency uses the usual rare-value copy rule.
Explicit marks requested single literals as copy targets in that domain. The nested continuity
samples add two to six exchanges per dialogue including changes of subject, misunderstandings
and known limitations. The full module contains just 32 distinct assistant replies. Some scene
combinations have abrupt transitions. Rehearsal adds 6,000 short SODA prefixes with at least two
exchanges and representable targets. Its [selection report](rehearsal-6000/selection.json)
counts distinct normalized answers. The original SODA speakers can express personal experiences.
All results concern one initialization and equal epoch counts. Higher volume also increases updates.

## Reproduction

Use the [Spark environment](../../spark/README.md) and a built sibling nlu-demo for the reader.
The checked-in syntax CSVs and cached panel readings suffice for the comparisons. Run the reader
commands without archive arguments to refresh the inputs when intentionally changing a reader.

```sh
F=experiments/e13_dialogue
D=${WIREVM_DATA:-../external-data/wirevm}
python "$F/audit_practice.py" practice-values social-practice > "$F/audit-values.json"
python "$F/audit_practice.py" practice-continuity > "$F/audit-continuity.json"
python "$F/diversity.py" social-practice practice-continuity > "$F/diversity.json"
node "$F/panel.mjs" rvss "$D/models/social-browser.zip" "$F/current.json"
WIREVM_GUARD=1 node "$F/panel.mjs" rvss "$D/models/social-browser.zip" "$F/current-guard.json"
node "$F/panel.mjs" brainvss "$D/models/social-browser.zip" "$F/current-brainvss.json"
node "$F/contrast.mjs" rvss "$D/models/social-browser.zip" "$F/current-contrast.json"
node "$F/history.mjs" "$D/models/social-browser.zip" > "$F/history.json"
bash "$F/base.sh"
python "$F/fit.py" "$D/models"
python "$F/fit.py" "$D/models" --modes continuity --extra practice-continuity --limits 0 4000
python "$F/mix.py" "$D/models" 6000
bash "$F/eval.sh" frequency explicit continuity-4000 continuity-all rehearsal-6000
WIREVM_GUARD=1 node "$F/panel.mjs" rvss "$D/models/e13/continuity-all/browser.zip" "$F/continuity-all/rvss-guard.json"
for name in continuity-4000 continuity-all rehearsal-6000; do
  node "$F/contrast.mjs" rvss "$D/models/e13/$name/browser.zip" "$F/$name/contrast.json"
done
python "$F/results.py" > "$F/results.json"
```

For changed replies review again before summarizing. Supply one-based row numbers to review.py
with --natural and --awkward. Other open rows count as wrong. The guard can be evaluated
separately by setting WIREVM_GUARD=1 for panel.mjs. To evaluate a private session, keep one raw
user message per line in a local .txt file outside Git. Pass its path without the extension to
replay.mjs read. The baseline, single and guard modes additionally take a portable model archive
and an external destination. Pass local result paths to results.py for aggregate counts.

## Results for rVSS

| Specialization | Extra training wires per pass | Distinct replies of 48 | Natural | Awkward | Wrong | Single value of 16 |
|---|---:|---:|---:|---:|---:|---:|
| Before practice | 0 | 33 | 1 | 7 | 40 | 0 |
| E12 public weights | 260,133 | 19 | 7 | 8 | 33 | 0 |
| Values, frequency | 396,173 | 34 | 3 | 6 | 39 | 11 |
| Values, explicit | 396,173 | 31 | 7 | 9 | 32 | 11 |
| Explicit + 4,000 longer dialogues | 586,392 | 22 | 10 | 5 | 33 | 11 |
| Same 4,000 + alignment | 586,392 | 24 | 12 | 7 | 29 | 10 |
| Explicit + 14,452 longer dialogues | 1,080,422 | 20 | 7 | 8 | 33 | 9 |
| Full continuity + SODA rehearsal | 1,326,528 | 30 | 9 | 5 | 34 | 8 |

The 70-turn panel never triggers truncation for the public model. The guard leaves all 70
answers unchanged for both the public model and the full continuity variant. This test uses
short sessions and cannot substitute for a long replay.

The paired reading test supplies an example of the limitation. After the same greeting, the
public model responds positively to both “I feel great” and “I don't feel great”. The rVSS
reading retains the negation. Mixed rehearsal separates those cases but answers “I passed”
and “I failed” identically. The larger continuity run removes internal repetition from the
twelve-turn replay under original decoding, with one identical pair of consecutive replies.
Its general social score is unchanged. The public browser keeps E12 weights. With the new
guard it stops three times on that session. Two adjacent pairs have identical answers.
That session exposed the issue and influenced training topics. It is diagnostic data only.

## Training signal for the first wire

[Alignment](alignment.py) repeats the 4,000-dialogue comparison with one auxiliary loss.
The causal state at the assistant role boundary is trained to score the recorded answer's
normalized 384-component lexical VSA sum against other sums in the batch. The target excludes
role and sentence markers, skips single-wire exercises and requires both reply boundaries
in the supervised span. The similarity scale is 12 and the loss weight is 0.05. Duplicate
bundles can share a batch, so the absolute loss has an irreducible component. Identical
bundles also cannot teach distinctions erased by summing, including role and order. There
is no extra network at inference. A [separate check](check_alignment.json) compares 963
labels with independent sums computed directly from parsed wire values for 384 dialogues.

```sh
python "$F/check_alignment.py" "$D/models" > "$F/check_alignment.json"
python "$F/fit.py" "$D/models" --modes aligned --extra practice-continuity --limits 4000
bash "$F/eval.sh" aligned-4000
node "$F/contrast.mjs" rvss "$D/models/e13/aligned-4000/browser.zip" "$F/aligned-4000/contrast.json"
```

With the same [29,229 training dialogues](aligned-4000/train.json), initialization and three
epochs, 60,782 training replies per epoch supplied auxiliary targets. The [rVSS run](aligned-4000/rvss.json)
gave 12 natural, 7 awkward and 29 wrong social replies, with 10 out of 16 exact values. With
brainVSS, the split was 12, 6 and 30, also with 10 correct values. In the paired test the model
responded appropriately to the exam and negation contrasts and still missed feedback polarity.
There were no adjacent duplicate replies on the private session, although content recurred
after a gap. A two-answer gain over the matched control on 48 social turns is inconclusive.
The result does not justify replacing the published weights.

For the next test, keep lexical alignment as a control and compare against training on pairs
sharing the same prior history but differing in a decisive fact or instruction. Use separate
scene families for evaluation, count wins and regressions within the same conversation, and check
repetition beyond adjacent turns. In particular, measure both sides of each contrast in context.
