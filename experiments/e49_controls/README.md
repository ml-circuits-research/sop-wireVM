We held the model fixed and changed facts, available fields and unseen noun classes.<br>
The catalog response followed the hidden value in 99/100 trials. Retaining unanswered turns raised explicit multi-turn accuracy from 207 to 225 out of 240.<br>
Use explicit source checks. Keep ambiguous nouns and the separate single-sense transfer panel visible in every report.

## E49 · What depends on evidence?

The [E48 weights](../../models/toolVSS-e48.zip) are frozen for every test.
The model sees the common menu. E48 and the first two controls use the
original replay behavior for reproducibility. Only the user input survives
a failed assistant turn in the corrected session.

### Which decisions were learned?

At training time, the source module restricts the family of operations
explored for labels. At run time, the model can choose inference, assessment,
topic extraction, owner resolution and, if results are attached, catalog
inspection. After the call it sees the result and ranks the legal next calls.
The model never receives a family label. The available arguments and
contracts still constrain its choices. The policy might recognize a question
pattern without understanding each word.

A catalog inspection offers all three actions. Inference offers acknowledgment,
an evidence-backed answer or withholding. A rejected action stops the turn.
The SOP rules and graph traversal **inside** inference are programmed.
The trained model has no independent operation for each ontology hop.
The selected form and noun determine a follow-up. Social wording comes
from a small curated bank. None of these tests demonstrates autonomous
open-ended reasoning or operation of a live service.

### Interventions

The [catalog audit](results.json) uses 100 E41 test restaurants excluded
from training. The eight request forms are familiar. The read-only tool
uses recorded restaurant data. We vary which field is already visible
and whether one or two restaurants are available. For the fourth condition,
we change the hidden requested value to a different record's value without
changing the request or visible field. A hit requires the correct operation
sequence, record and field plus decoded text. All three main cases passed
in 99/100 triples. The same 99 lookups also returned the changed value.
One lookup stopped after inspection.

In the owner test, all conditions use the same 120 pairs with two links
and swapped facts, measured in [audit.py](audit.py). The original seven
species include four ambiguous labels. The path from kitten goes through
young mammal, which the graph does not directly classify as mammal.
The explicit condition replaces the species assertion with its intended
general category. Missing removes both class facts. The expected response
then requires withholding. The labels are used only after a run.

| Condition | Inference status | One message | Original multi-turn |
|---|---|---:|---:|
| Species | 80 supported, 118 ambiguous, 42 unknown | 80/240 | 71/240 |
| Explicit category | 240 supported | 240/240 | 207/240 |
| Both classifications removed | 240 unknown | 240/240 | 236/240 |

There were no factual answers in the one-message missing condition.
This checks whether concrete values depend on supplied premises.
It is not an accuracy estimate for arbitrary questions.

### Turn loss and independent transfer

Of the 33 explicit multi-turn failures, [18 followed a discarded user
turn](original.json) and 15 skipped inference. Previously an unanswered
turn erased the user's input as well as the failed actions. Format 2
now records that user turn with its source identity and no generated
assistant facts. [Replaying the same cases](retained.json) gave 225/240,
with all 15 remaining failures skipping inference. This is a development
comparison on the same panel.

The [transfer panel](transfer.json) uses five other single-sense parent
classes and 97 new child labels selected by the inverse hyponym links in
the original WordNet source. Subjects use a different pool from E44.
The shared ontology still supplies the knowledge, so this tests use of
unseen values with known forms. We used up to 20 pairs per class and kept
all reading failures. Aircraft supplied 17 pairs. A success requires the
correct name from the proof and the answer action. Both variants passed
in 97/97 pairs for one message and 94/97 for several turns (190/194 final
answers). This panel was chosen to isolate the unambiguous case after
seeing E48 failures. It cannot replace those failures in an overall score.

### Reproduction

After [E48 preparation](../e48_reasoning/README.md#reproduction), using
the same environment and the original E41 fixtures, run

```sh
python experiments/e49_controls/audit.py
python experiments/e49_controls/memory.py original
python experiments/e49_controls/memory.py retained
python experiments/e49_controls/transfer.py
```

For a local conversation with evidence, run

```sh
python -m wirevm.converse --strategy toolVSS --models models/toolVSS-e48.zip --explain \
  --ask "Mia owns Rex." --ask "Rex is a poodle." \
  --ask "Who owns a mammal?" --ask "Is Rex a reptile?"
```

The measured output was “Got it.”, “I understand.”, “Mia.” and
“I don't know.” The final question lacks a proof of exclusion.
The [trace](session.json) shows the source IDs and competing choices.
