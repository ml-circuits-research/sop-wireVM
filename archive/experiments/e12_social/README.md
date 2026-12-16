# E12 · Small talk on a static site

We adapted wireVSS for short English social exchanges and packaged it for local inference.<br>
The 17,316 training conversations used just 25 distinct assistant responses, as [E13](../e13_dialogue/README.md) later confirmed.<br>
Keep this release as the public baseline while testing longer conversations.

This is an English fluency trial. The criterion is a natural, plausible next turn that fits the
speaker's mood and meaning. A sympathetic response or a follow-up question can succeed without
solving a practical problem. A mismatch of emotion, invention of a name or unrelated subject fails.
We keep awkward language separate. Punctuation and order matter only when they affect meaning.
There are no tools, external knowledge, pretrained semantic embeddings or scripted inference replies.

## Scale

Start from [pure-10](../e11_scale/pure-10/train.json), before the service exercises. [Wire counts](../e11_scale/volume.json)
give 25,795,125 logical wire occurrences in 4,294,738 circuits. Of those, 12,990,423 wires in 2,129,244
circuits are prediction targets. Boundary positions and overlapping context are excluded. E12 adds
the following nested subsets, each trained independently for three passes from that same export.
The scaled decodeNL is fixed across all three. Each signal comes from soplang-nlu syntax circuits.
The common predictor input is structural and lexical VSA only.

| Extra training items | Extra circuits per pass | Extra target wires per pass | Natural replies out of 30 |
|---:|---:|---:|---:|
| 1,000 | 4,761 | 9,173 | 11 |
| 4,000 | 18,930 | 36,778 | 17 |
| 17,316 | 82,229 | 159,501 | 20 |

[Review results](results.json) and [paired inputs](../e11_scale/social.csv) cover 15 two-turn exchanges.
The social training data use 25 authored response families with phrase and prefix variations. The
development panel informed those themes. The [audit](audit.json) confirms no identical prompt after
case folding and removal of outer spaces and common end punctuation in the new practice module.
Variants, similar topics, and overlap with general pretraining remain possible. This is an unblinded
single-reviewer development test. A plateau on social data has not been demonstrated.

## Browser trial

The [portable export](browser.json) uses the [largest run](volume-17316/train.json).
The [parity test](parity.json) compares the generated SOP and text from the same 30 inputs
in Python and JavaScript. All 181 emitted wires matched the proposed factors after unbinding.

| Syntax reader | Natural | Awkward | Off topic | Median warm time in Node |
|---|---:|---:|---:|---:|
| [rVSS](rvss.json) | 21 | 3 | 6 | 114.5 ms |
| [brainVSS](brainvss.json) | 19 | 4 | 7 | 265 ms |

Times include syntax and prediction after model opening. They are device-specific. Both readers
produce 26 of 30 equivalent input circuits after normalizing reference identifiers. The raw trace's
sameInput flag checks byte identity including names. A two-reply difference cannot establish a
reader ranking. The model reacts appropriately to some good news and mishandles loneliness, a
nickname change and leave-taking. A prior turn can change the result for the same utterance.
The browser reserves context for generation and the output can diverge on longer exchanges.

## Reproduction

Use the [Spark setup](../../spark/README.md) from the checkout root. The committed CSV domain
is ready to use. For regeneration run `python3 spark/social-data.py` followed by
`python3 -m wirevm.textdata build --name social-practice --dialogues ../external-data/wirevm/social-practice.jsonl --licence original --jobs 10`.
The generator is confined to the training path. Inspect new replies before recording a new review.

```sh
F=experiments/e12_social
D=../external-data/wirevm
python3 "$F/audit.py" > "$F/audit.json"
python3 "$F/fit.py" "$D/models"
python3 browser/export.py "$D/models/chat-social-17316.zip" "$D/models/social-browser.zip" > "$F/browser.json"
node browser/check.mjs "$D/models/social-browser.zip" "$F/volume-17316/social.json" > "$F/parity.json"
node ../nlu-demo/scripts/build.mjs "$D/models/social-browser.zip"
node ../nlu-demo/tests/reader-panel.mjs
```

`review.py` transcribes the original contextual judgments for the archived responses. The review
CSVs contain hashes. Never reuse these grades for changed answers. See [the runtime](../../browser/README.md).
