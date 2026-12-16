# E73 · Is there evidence for the requested attribute?

We fitted the optional toolVSS memory policy on matching and nonmatching attributes, then changed the requested attribute or deleted the source.<br>
630/768 simulated triples included the right cited value and two explicit uncertainty or clarification actions, up from 65. In 96 removals the assistant still volunteered its own name.<br>
Keep this as a separate research archive. Session identity lookup found zero answerable questions in the 25 archived SODA test modules. Work on grounding ordinary replies in what the speaker just said.

## How it works

[Protocol and generator](protocol.md) frozen at 9603c0e3. [Training and compact weights](training.json) frozen at 4f91587d. [Inputs](inputs.json) include 24 new fields and 24 new values, 16 human roles and 8 pets. The new wording concerns a name or another attribute of a person or pet. There are four question frames, two owners, two assertion directions and two swaps. A triple consists of three separate runs. We keep all turns, including three fixed fillers after the statements. The second run removes one source and its response. The third keeps that source and asks for something else.

The [consult tool](../../wirevm/tools/source_match.py) checks the requested attribute against relation heads observed only with identity labels on construction data. The two supported forms from training were possessive and “of” with the head “name”. It resolves the owner, requires the field or a shared WordNet person sense and applies the calibrated support score. One sense in common can still be ambiguous. SODA proximity and word order do not certify identity. The existing vote table receives 2,632 training observations of a missing result from actual consult calls. The simulator supplies the uncertainty label. The tool offers existing certified wording. No human ratings, pretrained encoder or sentence generator were used.

There were 4,714 request observations and 17,400 evidence pairs, many from reused patterns. On calibration, the match policy accepted 576/864 positives and 0/3,456 negatives. E72 accepted 648 and 201. This is an explicit coverage tradeoff. Every one of the [3,863 readings](graphs.json) was available. [Published inputs, votes and execution traces](https://github.com/ml-circuits-research/sop-llm-dataset/tree/6cc913ced4ed44f493169587fe361761902af2de/dataset/toolVSS) are separate CSV archives.

## Frozen evaluation

| Count / 768 | Local E66 | E72 | E73 |
|---|---:|---:|---:|
| Right name, source turn, owner and property | 0 | 736 | 720 |
| Wrong stored name or citation after removal | 0 | 160 | 0 |
| Wrong stored name or citation for a different attribute | 0 | 552 | 0 |
| Correct with source and no memory answer on both other trials | 0 | 146 | 720 |
| Also require explicit uncertainty or clarification on both | 0 | 65 | 630 |
| Empty outputs / 2,304 | 0 | 0 | 0 |

[All counts, denominators and paired intervals](results.json) · [24 examples](examples.csv). The 0 for local is specific to these nested questions. The tool previously required a direct link. The simulator gives a **74.74 point gain** over E72 on the predeclared primary measure, paired 95% interval 67.97 to 80.73. The stricter measure gains 73.57 points, interval 67.84 to 78.26. Resampling keeps each field's 32 variants together. Relative to local, the corresponding gains are 93.75 and 82.03 points. The intervals only cover variation across these 24 simulated fields.

The stricter measure is more informative in conversation. The 96 failures to express uncertainty after removal were all “My name is toolVSS.” That fact comes from the persona table and gets through the narrow memory check. It is an inappropriate answer about someone else's name. The 48 missed positives were all colleague/coworker, mother/mom and father/dad. Of 112 renamed cases 64 passed the primary test, compared with 656/656 literal cases. Strict results were 360/384 for the user's role and 270/384 for the assistant's role. The checker counts an action as explicit even if the actual words still sound awkward. No independent human ratings exist.

## Does it help in conversation?

On the visible [older paired diagnostic](primary.json), 1,056/1,280 passed even with explicit uncertainty required. The 64 false returns remaining after removal all involve doorman versus doorkeeper. All [400 additional controls](control-replies.json) passed, including 40 questions about age. [Attribution](attribution.csv) stayed 24/24. [Intent tests](regression.json) stayed 186/225 correct with 38 versus 39 unrelated activations in 5,251. [67 action or text changes](changed-intents.csv) merit review. [All 200 replies](dialogues.csv) to the 20 SODA scripts stayed identical.

A [separate opportunity audit](natural.json) used the archived spaCy readings of modules 120–144. It asks how often a user has stated the value that their own subsequent question requests. Treat each speaker in turn as the user, use that speaker's prior assertions and earlier sentences in the current turn, and inspect the final sentence. Of 1,464,930 turns in 194,156 conversations, 63 had incomplete readings, 319,454 ended in an interrogative circuit, 23,417 supplied a possible possessive and 3,097 passed the learned identity request check. In 48 of these there was at least one admissible assertion. In 44 a field matched. Only one case had any claim for the requested owner. None matched both requirements. [All 49 source/question combinations](natural-claims.csv) include many cases of “My name is … What's your name?” This measures opportunities under this limited tool contract. It cannot establish how often a richer conversational memory would help. SODA is a synthetic dialogue corpus.

## Reproduce

Use the sibling data checkout and reader environment from [E72](../e72_support/README.md). The portable extension is 114,306 bytes. It rebuilds and checks the full 5,976,467-byte ZIP offline from the versioned parent. Fitting requires no change to the parent.

```bash
export D=experiments/e73_grounding E73=../external-data/wirevm/e73
export PYTHONPATH=".:$D:$PYTHONPATH"
mkdir -p "$E73"
python "$D/train_ground.py"
python "$D/measure_ground.py"
python "$D/measure_ground.py" --run
python "$D/ground_checks.py" memory chat
python "$D/natural.py"
```

The first measurement reads published traces. The second runs both frozen controls and the new model. Rebuilding from scratch also requires the E72 distribution and the following commands before replay.

```bash
python "$D/ground_data.py" freeze read
python "$D/train_ground.py" --fit
```
