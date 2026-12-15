# E72 · Selecting a source in toolVSS

We trained toolVSS to locate the relevant user assertion and tested each question twice, with and without that assertion.<br>
928 of 1,280 simulated pairs passed, up from 80. With the fact removed the new model gave another name 208 times. None of 200 SODA replies changed.<br>
Keep the local and browser versions unchanged. The next challenge is refusing insufficient evidence and distinguishing a person from an attribute of that person.

## What improved

The optional consult scorer learns to recognize requests from rVSS syntax outside the possessive phrase. It compares the requested field and owner to observed claims using small logistic classifiers, WordNet 3.1 person senses and SODA 0–119 neighborhood counts. It can read “Clara is my doctor” in either direction. A returned value must come from a user clause. The stored name, test role dictionary and simulator IDs never enter the scorer. The policy, other tools, wording and decoder are inherited from E66 on E63.

[Protocol](protocol.md) and [frozen inputs](frozen.json) were committed at e566ca0b. The [split correction](split-audit.md) and [model](fit.json) were frozen at 0ad027dc, before test scoring. There are 17,400 fitting pairs, derived from 2,270 question observations and 762 usable claims, including older E38 examples. Many observations repeat. Calibration has 4,320 pairs. [All 5,242 distinct texts parsed](read.json). This does not establish the correctness of their readings.

| Simulator outcome | E66 | E72 |
|---|---:|---:|
| Correct value, owner and citation, then withhold after source removal | 80/1,280 | 928/1,280 |
| Same test, require a scope or clarification action when missing | 40 | 568 |
| Source present, correct answer | 80 | 1,072 |
| Source present, wrong citation | 0 | 16 |
| Source removed, wrong value | 0 | 208 |
| Both swaps of source values and order correct with evidence present | 40/640 | 536/640 |
| Pair passes with original property term | 80/640 | 496/640 |
| Pair passes with alternate term | 0/640 | 432/640 |
| Empty replies in either condition | 0 | 0 |

[Primary data and intervals](primary.json) show a gain of 66.25 percentage points, paired 95% interval 51.25 to 78.75, resampling all variations together for each of 20 role groups. The intervention removes a turn so the ensuing bot replies may also change. An acknowledgment such as “Got it” passes the loose missing test. A clarification can still be inadequate. [Twenty examples](examples.csv) use one fixed slice of the simulator, with four common fillers omitted for readability.

## What failed

Balanced accuracy accepted 201 of 3,456 negative calibration pairs. SODA proximity and reversed word order can lift an unrelated role above the threshold. Of 208 unsupported answers, 64 involve doorkeeper and doorman, treated as distinct by the simulator even though they can be synonyms. Omitting that entire group leaves 144 unsupported answers in 1,216 trials, including 48 for repairman and plumber. This sensitivity check does not change the result.

On [400 controls](control-replies.json), the model followed all 80 changes and withheld on all 160 denials, hedges, reported claims and actions. It supplied the name in **all 40** requests for the person's age. The three other unrelated question forms had no false citations. [Earlier memory diagnostic](earlier.json) improved from 96 to 544 of 768 sessions, with zero incorrect citations in 384 older removals. Those easier controls miss the new failure.

[Regression checks](regression.json) preserve 24/24 source controls, 186/225 correct intent actions and 39/5,251 unwanted activations. [Ten other turns](changed-intents.csv) changed wording or action. [Twenty ten-turn SODA replays](dialogues.csv) are identical, including “I do not have feelings” in response to a missing tennis racket. Fixed user turns come from human-style scripted dialogues and do not adapt to our replies. These tests show no gain in general conversation.

## Reproduction

Use the sibling [dataset at 7097dfcd](https://github.com/ml-circuits-research/sop-llm-dataset/tree/7097dfcd152f1c515aae0a2670628a3e09a6e00a/dataset/toolVSS) and the same reader and raw intent inputs as [E71](../e71_brain_similarity/reproduce.md). CSV archives have at most 999 records plus the header. Source data, caches and rebuilt full models stay external. The Git distribution [source.npz](source.npz) is a 674,033-byte extension. It reconstructs a standalone 6,537,294-byte archive from the committed parent and verifies both hashes.

```bash
export E72=../external-data/wirevm/e72 E71=../external-data/wirevm/e71 D=experiments/e72_support
export SOPLANG_NLU_ROOT=../soplang-nlu E60_WORK=../external-data/wirevm/e60
export PYTHONPATH=".:$D:experiments/e71_brain_similarity:experiments/e70_semantics:experiments/e54_expect:experiments/e60_intents:experiments/e58_replies:experiments/e57_affect:experiments/e56_policy:experiments/e48_reasoning:experiments/e38_dialogue"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p "$E72" "$E71"
python "$D/distribution.py"
python "$D/audit72.py"
python "$D/support_eval.py" primary controls earlier
python "$D/regress.py"
```

For a full rebuild from the published observations, run the following before replay. Reader generation requires soplang-nlu. The hash check for fitted floats targets the original CPU and linear algebra backend. The compressed extension allows inference without fitting again.

```bash
python "$D/scenarios.py" archive
python "$D/scenarios.py" read
python experiments/e71_brain_similarity/asset.py
python "$D/fit_support.py"
python "$D/distribution.py" --extract
```

## Independent check of the statement validator

A source selector may choose an earlier statement but cannot change its wording. To bound its potential, [give both validators the intended statement](claim_ceiling.py) from each of the 1,280 held-out trials. Require positive polarity, owner, role and value. The [measured ceiling](claim-ceiling.json) is 640 pairs with session.claim, even with perfect retrieval and abstention on removal. It accepts each of the 640 subject-first forms and none of the 640 inverse forms. The existing projected_claim accepts all 1,280 in this diagnostic. This is an upper bound with a supplied source. It gives no credit to any retrieval model.

~~~bash
PYTHONPATH=.:experiments/e54_expect python experiments/e72_support/claim_ceiling.py
~~~

## Separating source selection from the labels used to train it

The [learned link study](../doors/README.md) changed the selector and the labels together. We independently isolated the second change while keeping the original timeline handling, question classifier, features and assertion validator. Give a support label to the original positive only with an identical role term or a WordNet noun sense shared by both terms. Mark other positives unsupported with the available evidence. Fit the original scoring function again and calibrate its cutoff on the correspondingly relabeled calibration fold. We first refitted the unchanged labels and checked the original coefficients and cutoff. All dialogue tests then ran from a rebuilt archive. The [revised training pairs](https://github.com/ml-circuits-research/sop-llm-dataset/tree/53761606/dataset/toolVSS/door-pairs-train-v1) and [calibration pairs](https://github.com/ml-circuits-research/sop-llm-dataset/tree/53761606/dataset/toolVSS/door-pairs-calibration-v1) retain their original labels.

| Actual result | Original | Revised training labels |
|---|---:|---:|
| Full pair succeeds including removal | 928/1,280 | 1,056/1,280 |
| Wrong value after removal | 208/1,280 | 64/1,280 |
| Withheld on retraction, uncertainty, report or action | 160/160 | 160/160 |
| Correct after explicit correction or replacement | 80/80 | 80/80 |
| Withheld on an age question | 0/40 | 0/40 |
| Earlier two-question sessions | 544/768 | 528/768 |
| Earlier removals with a false citation | 0/384 | 0/384 |

Relative to the original, the change is +10.00 percentage points [3.75, 17.50] on complete pairs and −11.25 [−21.25, −3.75] on wrong values after deletion. The 95% intervals resample the 20 simulated role groups. The earlier panel lost 16 sessions, all using alternate terms. Exactly 1,116/17,400 training rows and 288/4,320 calibration rows changed. A missing sense does not establish that terms are unrelated. The 24 attribution checks passed. The intent panel recorded 186/225 correct and 39/5,251 false activations. Replaying 20 ordinary SODA histories changed none of the 200 responses against the parent. Keep the compact alternative for further evaluation. The role-label gain is specific to the controlled setting.

[Measured results, replacement coefficients and archive digest](evidence-labels.json) · [Reproduction](evidence_labels.py). Use the environment above. The second command reconstructs the separate archive from the coefficients without fitting. The original archive is preserved.

~~~bash
python "$D/evidence_labels.py"
python "$D/evidence_labels.py" --build
~~~
