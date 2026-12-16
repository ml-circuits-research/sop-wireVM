# E23 · Knowledge, novelty and dialogue context

We taught wireVSS facts, definitions and jokes on 64 subjects, then tested combining facts and shifting attention between subjects.<br>
The compact experimental model joined two facts for 13/32 reserved subjects and scored 87/131 on social turns versus E18’s 96/131.<br>
Keep the E18 demo and use the context experiment for research. Check both known and unfamiliar subjects before deployment.

## What changed

All arms use the E18 brief wireVSS architecture, frozen decodeNL and direct greedy generation.
The wire encoder uses SOP Lang Syntax roles, keys, typed values and references.
The model sees only points from the dialogue and its own generated history.
No source text, search engine, joke lookup, answer template or topic list is used at inference.
A fixed seven additional literal points make every target representable. The zero-update
export gave the same text on all 178 existing scripted turns as the original E18 package.
When a known topic value is available in the input we train the pointer action as in E22.
The E23 vocabulary is shared across arms including the zero-update control.

The [four pinned modules](../../dataset/README.md) are stored separately, compressed and sourced.
They contain 128 adapted ConceptNet relations, 64 short Simple English Wikipedia leads and
16 project-written jokes. There are four prompt/context variants per answer. The resulting
832 examples contain 8,373 wires including 4,212 supervised reply wires, before repetition.
We filtered and manually selected common subjects with two usable relations and a definition.
This is a closed set with a limited number of question forms. It does not test general knowledge.

* The 16, 32 and 64 subject mixes are nested. We tested 8 and 24 passes with AdamW at
  0.00004 and input dropout 0.10. The larger mix also ran to 48 and 96 passes (deep).
  The objects, wiki and facts arms use just the named modules, with facts combining
  objects and wiki. Size and update counts vary. These comparisons are exploratory.
* Fast uses 0.00018 and input dropout 0.03. The two changes were made together.
  At 24 passes single-fact recall rose from 1/64 to 62/64. At 96 passes even the
  slower configuration reached 64/64. Extra passes alone yielded no two-fact answers.
* Pairs adds 128 two-fact replies and 256 extra follow-up examples on the first 32
  subjects (A). The other 32 (B) have individual facts and basic “What else?” turns,
  but no two-fact targets. All answers in these experiments come from training the network.
* Switch prefixes a previous exchange about a different subject to 272 examples in A.
  No B subject occurs in the added histories. The 1,216 examples contain 15,723 wires
  versus 13,593 for pairs, with the same 5,964 final reply wires. Each 48-pass run
  uses 3,648 updates including identical E18 rehearsal batches, 673,230 supervised wires
  and 94,834 sample presentations. Length-based grouping can change minibatch order.
* Continue takes the exported 48-pass pairs checkpoint and adds eight passes with the
  switch histories at 0.00004, with two practice batches for each knowledge batch.
  The starting weights are int8 and the optimizer restarts. Counts in train.json are incremental.

## Evidence

The [336 development probes](panel.json) contain six question styles including a free
second turn and 16 joke requests. Prompt texts differ from training. The [summary](summary.csv)
uses lowercased words without punctuation for strict recall. “Another” requires a different
known fact after a first known fact. “Pair” requires both object statements in one reply.
The same panel was reused to guide experiments. B holds out a training behavior while retaining
the individual subject facts. The final social judgments are separate from the recall metrics.

| rVSS input | Fact /64 | Definition /64 | Joke /16 | Another B /32 | Pair B /32 | Plausible social /131 |
|---|---:|---:|---:|---:|---:|---:|
| E18 | 0 | 0 | 0 | 0 | 0 | 96 |
| Fast 24 | 62 | 55 | 1 | 0 | 0 | 79 |
| Fast 48 | 64 | 61 | 0 | 0 | 0 | 86 |
| Pairs 24 | 63 | 30 | 1 | 13 | 2 | 84 |
| Pairs 48 | 64 | 61 | 5 | 20 | 5 | 93 |
| Pairs 96 | 63 | 61 | 4 | 25 | 6 | ungraded |
| Switch 24 | 64 | 60 | 1 | 22 | 1 | 81 |
| Switch 48 | 64 | 61 | 2 | 32 | 1 | 84 |
| Continue 8 | 64 | 61 | 2 | 30 | 13 | 87 |

The [change test](change.json) compares the same question alone and after a different
subject, preserving the model's own first answer. On B, pairs and switch at 48 passes
both got 32/32 alone. In context the counts were 6 and 32. On [abbreviated prompts](abbreviated.json)
the corresponding counts were 4 and 31 for “What about …?” and 5 and 23 for “And …?”.
The new history examples improve subject choice. The effect depends on wording.

The [reader comparison](reader.csv) shows that 13 of 16 joke requests had different
input circuits and 11 produced different replies for pairs at 48 passes. For example,
in “Got a funny joke about a drum?” spaCy links “about” to “joke” while rVSS links
it to “Got”. With the same network spaCy recovered 12 jokes versus 5 for rVSS.
This measures reproduction of the right joke, not how funny it was.

## New circuits and plausibility

[Scoring](score.py) preserves wire order, repeated keys, atoms and relative references.
Shapes suppress string values only. “New” compares the full ordered response against
all E18 final practice targets and the E23 modules, including unused subjects for small
arms. Earlier SODA pretraining is outside this index. “Joined” means the full response
is absent while all constituent sentence circuits occur separately. A word cue alone
is weak evidence. The strict recovery counts in the table require actual target words.

At 8 passes on 16 subjects the model produced 185 distinct responses and 183 new ones.
“A drum is a relief” illustrates why novelty alone is misleading. Pairs at 48 passes
produced 214 distinct responses, 9 new, with 96 distinct structures. All five successful
B pairs were new joins. For instance, “A bench is a long seat. A bench can be found in a park.”
These are combinations of existing sentence circuits. There is no evidence here of
general reasoning or reliable composition within a sentence.

The masked E17 review used shuffled model order per session and reused grades only
for identical histories. One assistant judge accepted natural and plausible generic
replies. [Pairs at 48 passes](wave-2/comparison.json) gained 14 and lost 17 plausible
turns versus E18, with a paired interval of −9.24 to +4.93 percentage points. [Switch](wave-3/comparison.json)
had more failures in free small talk. On a separate [30-turn review](free.json) E18
and pairs at 24 passes each had 18 acceptable turns. Pairs had six detail-bearing
responses including a terse echo. E18 had none. A suitcase was described as a flower
container. Familiarity with a question pattern can lead to confident nonsense on new subjects.
Labels d, n, g and x denote a plausible detail, natural response, generic response and
awkward response respectively. None of these judgments entered training.

## Experimental package

[chat-e23-knowledge.zip](../../models/chat-e23-knowledge.zip) contains Continue 8 and
decodeNL in browser format, 15,252,899 bytes. The [export digest](continue64-8/train.json)
matches the checked-in package. Local replay reproduced the same circuits and text on
all 30 turns. Use the [blind rating sheet](ballot.csv) to mark A, B, tie or neither.
Read each column as one conversation within a session. Column order changes by session.
The sheet is blank and has no effect on the model.

This checkpoint kept 23/32 explicit switches, 21/32 short switches and 32/32 “What about”
switches. Of 32 requests for two facts in B, it produced 17 multi-sentence replies.
Thirteen combined both correct statements. Four mixed in unrelated information, including
a school described as a place for storing cars. The full panel contained 238 different
reply circuits, 19 new, and 115 different structures, 11 new. The new structures include
mistakes. Further training should test when to decline an unfamiliar definition.

On the [second masked 30-turn review](followup.json) Continue 8 scored 22 plausible
turns including 7 with detail, 2 natural and 13 generic. The earlier E18 score of
18 came from a separate review of the same prompts. These small reused panels and
a single judge limit the comparison. The [larger panel](wave-4/comparison.json) showed
12 gains and 21 losses versus E18. The demo is unchanged.

## Reproduction

Use the E18 training environment, cached practice batches, the sibling dataset checkout
and the local soplang-nlu release. The checked-in modules already include all training
readings. The optional source rebuild uses extract.py with wiki and links on the local
snapshots. Run build_data.py with --restore to reconstruct the editorial selections
from the dataset, then without flags for the three base modules and with --dialog for the
extension. The publisher checks existing gzip content before accepting a rebuild.

```sh
export PYTHONPATH=.
Q=experiments/e23_knowledge
export WIREVM_CACHE=${WIREVM_DATA:-../external-data/wirevm}/e23/readings
python "$Q/check.py"
python "$Q/study.py"
python "$Q/study.py" fast64 deep64
python "$Q/study.py" pairs64
python "$Q/study.py" switch64
python "$Q/consolidate.py"
bash "$Q/run.sh" zero mix{16,32,64}-{8,24} {objects,wiki,facts}64-24 fast64-{24,48,96} deep64-{48,96} pairs64-{24,48,96} switch64-{24,48} continue64-8
python "$Q/score.py"
python "$Q/compare.py"
export WIREVM_READER=rvss
python "$Q/change.py" fast64-48 {pairs,switch}64-{24,48} continue64-8
python "$Q/change.py" report
python "$Q/short_change.py" {pairs,switch}64-{24,48} continue64-8
EXPERIMENT="$Q" MODEL_GROUP=e23 bash experiments/e20_generalize/eval.sh zero mix{16,32}-24 mix64-{8,24} facts64-24 fast64-{24,48,96} deep64-96 pairs64-{24,48,96} switch64-{24,48} continue64-8
python "$Q/free.py" run brief fast64-48 pairs64-24 switch64-48 pairs64-48 continue64-8
python "$Q/free.py" ballot
```

For each of the four social comparisons use the E20 masked review workflow with
masked.py. The saved blind.csv files record the judgments. For free dialogue run
free.py blind with either triplet above before entering the 30 grade strings via
rate or followup respectively. The key files stay in external storage.
