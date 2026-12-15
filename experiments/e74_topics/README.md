# E74 · Can a reaction carry the user's actual event?

We fitted a model to select an observed user clause and bind it to a licensed SODA reaction, with an exact re-read check.<br>
One of 2,000 isolated rVSS replies changed. All 200 replies in 20 conversations were identical. The change added no new information.<br>
Stop this approach. Keep the existing candidates. Expanding reflection on the basis of syntax alone can turn self-criticism into an insult.

[Protocol](protocol.md) · [Fit plan](fit-plan.md) · [All delivered changes](changes.csv) · [Twenty fixed dialogues](review-20.md) · [Key](review-key.csv)

## Data

The source is SODA, a synthetic dialogue corpus. We explored 5,360,054 adjacent speaker changes in modules 0–99. There were 638,019 with a common nominal head under the extraction filter and 430,930 with a short candidate sentence. A noun can be incidental. Some frequent patterns invented a preference or experience for the assistant. We instead required an entire source proposition. A human curated 13 recurring lead-ins and grouped them into three families. [Counts and examples](evidence.csv) identify their source rows. Only the introductions can be reused. The content clause must come from the current user.

From eligible first-person sentence candidates in the archived spaCy readings we derived a weak training target. In the next speaker's reply find a permitted prefix and a second-person continuation. Label the unique source sentence sharing the most alphabetic words of at least four characters, minimum one. Overlap alone can mislabel a sentence. Keep one in twelve of the other rows by deterministic hash. [214,156 fit examples](train.json) include 5,832 positive, 332 sympathetic, 3,349 neutral and 204,643 other rows. [Calibration](calibration.json) uses all 488,980 rows from modules 100–119. Both numbers refer to candidate sentences. [Fitting](fit.json) used eight CPU epochs, without external encoders. Construction and evaluation reuse the same module boundaries as earlier experiments. Earlier runs have seen these domains.

## Prediction and execution

We froze the protocol and panel at d603fa61 and the trained extension at d9caa4b2. [Held-out](held.json) results on modules 120–144 use the [same proxy](test.json). A sentence counts as eligible for the neutral family only in a multi-sentence turn. The numerator counts exact family matches for that source sentence. It does not measure semantic acceptability.

| Family | Eligible | Reference | Selected | Match |
|---|---:|---:|---:|---:|
| Positive | 163,069 | 545 | 1,658 | 147 |
| Sympathetic | 163,069 | 15 | 54 | 1 |
| Neutral | 153,399 | 258 | 451 | 28 |

The runtime only realizes the parent's selected reaction if the prediction agrees with it. It changes the speaker perspective and checks the entire linked proposition including repeated fields, reference sharing and outgoing relations. The answer must be a stable decodeNL reading. In the end-to-end audit we re-read and compare the committed circuit after applying the machine's ordinary answer namespace. The initial audit compared raw identifiers across namespaces and stopped. The audit now applies that namespace on both sides. No scoring or policy change was required.

On the [isolated sample and dialogue replay](delivered.json), the one new certified binding increases the corresponding share by 0.05 percentage points, 95% paired interval 0 to 0.15. The user's last sentence about a concert was “I'm really enjoying myself.” The old answer was “I'm glad you're enjoying it.” The new answer was “I'm glad you're really enjoying yourself.” This is a rephrasing with no new information, no literal copy and no detail about the concert. There was no other change. Four unread turns stayed in the denominators.

| Check | Parent E73 | E74 |
|---|---:|---:|
| Questions in 2,000 independent messages | 302 | 302 |
| Questions in 200 sequential replies | 20 | 20 |
| Exact repeats within a dialogue | 20 | 20 |
| Empty outputs across 2,200 | 0 | 0 |
| Correct intent / 225 | 186 | 186 |
| False activations / 5,251 | 38 | 38 |

All [2,304 memory runs](memory-check.json) and [5,476 intent runs](intents-check.json) were unchanged. The 20 pairs are retained for inspection. Rating identical pairs would yield no preference evidence. The [unit checks](../../tests/test_grounded_reaction.py) cover a predicate swap, a changed owner or object, a nested relation, questions, corrections, uncertainty and contrast. Tone accuracy cannot be established from one delivered example. No independently labeled preferences were used.

## Where it stops

The [post-hoc diagnostic](room.json) isolates syntax from policy decisions. Of 2,000 isolated messages, 296 had an eligible clause. Of those, 123 passed the turn, action and tone conditions. For 110 of these the strongest compatible clause could be mechanically certified with the family's most frequent introduction. The family winner agreed in 62 of 123 and only one passed the cutoff. The three long-dialogue counts for available clauses, compatible cases and mechanically verifiable answers are 16, 4 and 3 out of 200.

The [diagnostic candidates](diagnostic.csv) are **hypothetical**. In one the user criticized themself and the mechanical reflection agreed with the insult. Another says “I'm sorry you're sorry.” Both pass the syntax check and neither went to the user. There is no justification for relaxing the cutoff to inflate coverage. The experiment does not demonstrate a conversation improvement.

## Reproduce

Use the [E72 environment](../e72_support/README.md), the [E73 distribution](../e73_grounding/README.md), CPU PyTorch and the [paired dataset](https://github.com/ml-circuits-research/sop-llm-dataset/tree/ef0ec4138c29b503130f37ecb9e8df89b9f17014/dataset/toolVSS). All runtime ingredients are in Git as small deltas. The [assembled ZIP](archive.json) takes 6,440,825 bytes and the additional weights take 464,465 bytes. No demo or parent weights were replaced.

```bash
export E74=../external-data/wirevm/e74 D=experiments/e74_topics
export PYTHONPATH=".:$D:$PYTHONPATH"
mkdir -p "$E74"
python "$D/assemble_topics.py"
python "$D/replay_topics.py"
python "$D/replay_topics.py" --run
python "$D/controls74.py" memory intents
python "$D/ceiling.py"
```

Rebuild all data before replay with the following commands. The optional noun count and prefix count scans only use construction data. The corpus already contains syntax for every source ID. The dataset stores labels and links to those rows, including sampled background during fitting. For calibration and test the background is exhaustive and recoverable from the generator, so only positive links are archived. CSV parts have a header and at most 999 records.

```bash
python "$D/mine_topics.py" 0 100 --scan
python "$D/harvest.py" 0 100
python "$D/event_data.py" freeze
python "$D/source_sample.py"
python "$D/event_data.py" 0 120
python "$D/process_topics.py" train calibration
python "$D/train_topics.py"
python "$D/event_data.py" 120 145
python "$D/process_topics.py" test
python "$D/train_topics.py" --test
```
