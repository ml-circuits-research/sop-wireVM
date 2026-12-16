We trained a toolVSS memory prototype with explicit speakers and owners.<br>
It got both owners right in 72/100 short sessions and 70/100 after 12 distractors.<br>
Keep provenance and measure routing separately from forced continuations.

## E38 · Can both roles survive a correction?

The primary test asks for the user's and assistant's properties separately
from identical histories. The sample covers names, dogs, cities and hobbies.
Statement order varies. Half of each panel has a correction. Longer sessions
insert 12 unrelated assignments. Each answer is graded against an independent
ledger. A successful pair requires both output circuits. The extra full measure
also requires every preceding response and record update. It does not grade
how natural an acknowledgement sounds.

| [Evaluation](evaluation.json) | Both questions / 100 | Whole scenario / 100 |
|---|---:|---:|
| Familiar forms, other sessions | 72 | 70 |
| Reserved question forms | 80 | 79 |
| Reserved values within attributes | 84 | 83 |
| Held-out cat attribute | 100 | 100 |
| After 12 more messages | 70 | 12 |

The held-out cat panel uses a much simpler reading than many hobby
statements. It is not evidence for arbitrary new topics. These are simulated
ledgers. The model chooses how to enter a workflow. In E38 the subsequent
calls have only one legal continuation. The possession rules and valence
lexicon are handwritten. The later [joint model](../e42_toolvss/README.md)
uses competing learned choices and drops the tone rules.

## Label quality

The first build allowed an unrelated tone operation to produce the requested
clarification when a fact was absent. We discarded those traces, required
absence evidence and replayed all rows. In v2 the 24 absent prompts all
require an actual empty lookup. The control scores above are from v2.
No LLM created new training examples.

On one CPU, using pre-read text, 1,000 attempted memory scenarios took 35.7 s
to search and encode. Of these 780 reached both questions. All 220 failures
involved the hobby attribute. A gerund often appears as a verb, outside this
prototype's nominal-value contract. The [export](prepared.json) includes
successful individual notes from incomplete sessions, 1,560 question branches,
42 short conversational controls and 24 absent-property controls. These are
3,647 single-turn traces. [All replayed](replayed.json) and
[passed native VM checks](native.json). The two branches share an index
and start from the same state. They are never appended to one another.

The one-word answer must be an assertion. The unconstrained decoder
[round-tripped 139/150 distinct candidate sentences](unconstrained.json).
Restricting the terminal punctuation of single-value answers to a period
gave [150/150](validation.json) with rVSS and validateSyntax. The old
model's weights are unchanged. The session stores both speakers' circuits.
A document passage and its nested attributions can be represented separately
but are not automatically inferred. See [DS36](../../docs/specs/DS/DS36-dialogue.md).

## Formulation evidence

[mine.py](mine.py) scans the first 120 SODA training modules, merging at most
3,000 frequent short reply sentences per module. [labels.csv](labels.csv)
records manually assigned families by rank. The phrases themselves come from
SODA. Grouping frequent utterances by shape alone does not guarantee equivalent
semantics. [soda.py](soda.py) also counts their exact single-sentence matches
and frequent unmatched shapes in 25 untouched modules. The [counts](soda.json)
measure surface coverage only. A match does not certify a working plan.
The 42 pilot social examples are too few for any conclusion about naturalness.

## Reproduction

Run from the repository root with the sibling dataset, language reader and
word library checkouts, the E29 Python decodeNL archive in external storage,
and the installed Python environment. The packaged prototype is retained
only for reproducing this experiment. Use toolVSS for the current strategy.

```sh
export SOPLANG_NLU_ROOT=../soplang-nlu WIREVM_CACHE=../external-data/wirevm/e38/cache
export PYTHONPATH=.:experiments/e37_planning CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
E=experiments/e38_dialogue
mkdir -p ../external-data/wirevm/e38
python "$E/mine.py"
python "$E/soda.py"
python "$E/read.py"
python "$E/check.py"
python "$E/pilot.py"
python "$E/replay.py"
node "$E/verify.mjs" <../external-data/wirevm/e38/runs.jsonl
python "$E/pack.py"
```
