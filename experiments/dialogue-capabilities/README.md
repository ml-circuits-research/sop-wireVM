# Dialogue capabilities before model choice

I ran 60 supplied programs on 32 distinct English utterances in the current 66-operation executor, both live and after Save/Open.
Two different histories can yield identical inputs where the correct continuations differ. Set queries also lack an answer operation.
Preserve the missing distinctions in public state and make query results usable before attributing these failures to a model.

## What ran

From the repository root with the usual rVSS Python environment, Node, sibling soplang-nlu checkout and built SQLite library, run

```bash
PYTHONPATH=. node experiments/dialogue-capabilities/check.mjs | cmp - experiments/dialogue-capabilities/report.json
```

[Cases](cases.mjs) supplies choices directly. [The report](report.json) records each English request, the reader's syntax, the exact SOP program, published results, final answer or rejection and source panel. [The checks](check.mjs) parse every program, validate pointers against the actual candidate mask and execute one transaction. Every turn runs again from a restored snapshot. Both executions must agree on input features, handles, types, text, outputs and destination snapshot. Failed transactions leave the parent unchanged.

The count includes setup turns, alternative continuations and eight intentional refusals. No trained policy, transcript, API or teacher is involved. rVSS runs on CPU through the standard [reading adapter](../../wirevm/reading.py) using a temporary cache. This is a check of specific capabilities. It gives no accuracy estimate.

## Five questions

| Scenario in the report | Observed behavior | Smallest useful follow-up |
|---|---|---|
| `ambiguousName`, `ambiguousRole` | Two people named Ada produce “Which one do you mean?”. An unrelated drawing edit leaves `dialog.clarify` intact. Repeating Ada fails without changing state. “My sister.” resolves to Paris. Two friends with different names can instead be distinguished by name. A clarification and one request for a missing fact can coexist. | Keep these as regression cases. `dialog-pick → frame-get → dialog-report` already closes the clarification. |
| `nameThenAge`, `cityThenAge` | The assistant first asks for a name in one run and a city in the other. Asking about age replaces the first question. After “I am 29.”, `dialog-pending` on “Paris.” fails in both runs. A direct `frame-set` can store either property if someone supplies the choice. | Give open questions separate identities and fields. Resolve one by reference and keep the others. Ask for clarification when multiple remain plausible. |
| `inverse` | Before the correction Rome has Ada and Tim. After moving Ada to Paris, Rome has Tim and Paris has Bea and Ada, with current claim IDs as proofs. `frame-related` also computes three distinct people. `frames.set` cannot finish a response or enter any argument slot in this menu. `dialog-report` rejects it. An unrelated catalogue acknowledgement can still finish with “I see.” | Let an answer operation consume the set and report its members or count with evidence. Test that a completed answer uses the query result. A successful commit alone is insufficient. |
| `lastCity`, `lastAge`, `unknownCity`, `unknownAge` | If the first lookup succeeds, one `dialog.mention` field distinguishes the two histories. “And Bea?” works with `frame-find → frame-lookup → dialog-report` when supplied the correct field. An unknown answer loses that distinction entirely. | Record the last requested field, subject and turn even for an unknown result. Distinguish a request from a confirmed fact. |
| `provenance` | A correction leaves Rome at turn 0 and Oslo at turn 2 in the saved journal. Only Oslo is active. A lookup carries the turn into the finding and source panel. The spoken answer is “Oslo.”, including when that same lookup is tried for “How do you know?” or a question about the earlier value. A library answer does cite its source. | Let the response request an explicit citation from the current finding. Historical lookup would require a separate operation exposing the selected earlier claim. Do not restore superseded values as active facts. |

## Where information disappears

These paired runs use the same current utterance in each branch. Both the saved SOP strings and the observable policy inputs are checked. The report stores SHA-256 over JSON-encoded values. The wire digest covers the ordered structural features, handles and pointer classes before the first action. The text digest covers the full prompt including the current request.

* After the second question in the name/city pair, even the saved worlds are identical. They remain identical after answering age. “Paris.” can be a person's name or their city. A policy can guess, but the public state no longer indicates which question it answers.
* When both facts about Ada are known, each question updates `dialog.mention.field` to its own property. The two copies of “And Bea?” have distinct policy inputs. The model still has to choose the corresponding predicate.
* When neither is known, the previous mention stays unchanged for both questions. The two policy inputs on “And Bea?” are identical. An oracle choosing `field.city` gets “Paris.” and one choosing `field.age` gets “27.” from the same state. More examples alone cannot recover that missing distinction.

See the [question and mention writes](../../browser/editor-dialogue.mjs), [saved and active state](../../browser/editor-state.mjs), [set operations and transaction checks](../schema_tools/frames.mjs) and [source display](../compare/inference.mjs). None of these providers was modified.
