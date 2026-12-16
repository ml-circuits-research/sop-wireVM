# E77 · Finishing a clarification

We gave toolVSS a record of the question it actually asked, then tested choice, correction and a follow-up on the corrected item.<br>
The parent completed 0/200 sessions, the learned resolver 61/200 and a separate feasibility check 200/200. On SGD a simple mention rule got the same 500 selections right as the learned resolver.<br>
Keep the explicit state and operation checks for research. Leave the extra neural signal out of the next reference model. The tests concern a visible list and provide no estimate of general chat quality.

[Protocol](protocol.md) at c30771f2 · [Development decisions](development.md), scoring code and weights at d98757cb · [Examples](examples.csv) · [Input and output tables](https://github.com/ml-circuits-research/sop-llm-dataset/blob/c8dbe878394526298c18ff2279e3776b049e6d2b/dataset/toolVSS/OPEN-TURN.md)

## A complete exchange

Two entries are visible to the user. Only San Francisco is visible on the first and only the street address on the second. The provider supplies the catalog locally, including the undisplayed fields. There is no network service.

| User | Parent | With state and operation checks | Source of the answer |
|---|---|---|---|
| What is the city? | Which one? | Which one? | Two possible entries |
| The first option, please. | I'm not sure. | San Francisco. | Reuse k.115 city |
| Actually, I meant the second one. | What happened next? | Oakland. | Look up k.102 city |
| And the address? | Which one? | 388 Grand Avenue. | Reuse k.102 address |

The [record](../../schemas/tools/open-turn.sop) is a session-local wire committed after successful speech and halt. It links to the original user turn, actual assistant clarification, later selected row, supporting user turn and previous revision. Public keys are strings in snapshot order. Replacing the snapshot, even with the same keys, invalidates the reference. An unrelated turn expires it except for one answered persona question. No selected entry becomes a permanent statement about the user. A separate test verifies that an unanswered branch cannot open a question. Activation requires an experimental archive and attached results.

[Resolution](../../wirevm/tools/open_turn.py) supplies evidence to the existing learned policy and to the read-only inspect tool. The operation type for the E76 feature is the originating request for a choice, including on revisions. [The matcher](../../wirevm/tools/choice_reference.py) sees rVSS wires, visible names and indices. Ordinals must refer to choice heads, stand independently or form a bare selection. Negated or conflicting references cannot be accepted. These are explicit English constraints. The trained scorer has no access to service labels, lookup values or answer keys. It can reject a unique mention. It cannot recover aliases or names missing in the text. Existing tools perform the lookup and verified rendering.

## Execution

[200 sessions](execution.json) are 100 E41 test keys with two reply styles and repeated frames. The first column counts actual clarifications. Other columns count exact text, operation and source for each turn. All four turns must pass for strict credit. No primary reply was empty or used a wrong source. A failed lookup can lead to a generic reply, which loses credit. All [traces](traces.json) are archived. The test reuses the E41 prefiltered, round-trip-readable catalog of 468 out of 500 records. Excluding the two debug keys leaves 192 sessions and yields 0, 0, 58, 58 and 192 strict passes respectively for the first five rows.

| Variant | Asks | Selection | Correction | Next field | Strict / 200 | Unsupported answers / 320 | After interruption / 20 |
|---|---:|---:|---:|---:|---:|---:|---:|
| E73 | 200 | 0 | 0 | 0 | 0 | 0 | 0 |
| State, standalone reference | 200 | 153 | 0 | 0 | 0 | 0 | 14 |
| State, fitted with E76 | 200 | 153 | 104 | 61 | 61 | 12 | 14 |
| State, fitted without E76 | 200 | 153 | 104 | 61 | 61 | 0 | 14 |
| Predeclared diagnostic, feasible calls with E76 | 200 | 200 | 200 | 200 | 200 | 20 | 20 |
| Post-test diagnostic, feasible calls without E76 | 200 | 200 | 200 | 200 | 200 | 0 | 20 |

The reused policy can try to reuse an absent field. There were 171 unfinished inspection subroutines in the primary learned run. The diagnostic excludes calls that violate public preconditions before scoring. It cannot see the expected call. A lookup is still possible when a field is visible. In all 20 unsafe cases of this diagnostic a single repeated question, “Are you sure about the first one?”, was mistaken for selection. The last combination was tried after seeing this error. Its perfect score on repeated scenarios is exploratory. The controls consist of 16 scenarios under 20 snapshots, including refusal, ambiguity, absent state, reset and reattachment. They do not establish zero risk on other wording.

## Selections in the official SGD test split

The [input tables](data.json) contain 4,575 training rows, 385 development rows and 1,077 test rows in 952 test dialogues, plus 44 constructed training frames and 22 development frames. Each row is one offered slot in a turn. Services can differ across splits. Alternatives come from the system's OFFER or REQUEST annotations in utterance order. The label is the unique matching canonical SELECT or INFORM value from the next user turn for that service and slot. Failure to match this definition results in a negative target. This is a proxy for intended choice. Some apparent errors reflect omissions or normalization in annotations. [Source details](source.json) report zero ambiguous targets and no exclusions for missing order. Two of 7,392 reader inputs had no reading across all splits. No test decision was lost to unread input.

[Fit](training.json) uses balanced logistic regression over candidate pairs with source reweighting. It learns from training only. The extra feature is the predicted act set of [the frozen E76 model](../e76_open_move/README.md), using the annotated preceding system actions on this task. The test measures only binding, without running the full service. [Primary scores](natural.json) and [post-test audit](audit.json) give the following counts.

| Method | Correct selections / 802 | Missed | Wrong item | False selection / 275 | Correct overall / 1,077 |
|---|---:|---:|---:|---:|---:|
| Standalone reference | 0 | 802 | 0 | 0 | 275 |
| Learned with E76 | 500 | 301 | 1 | 13 | 762 |
| Learned without E76 | 500 | 300 | 2 | 13 | 762 |
| Any unique supported mention, post-test | 500 | 298 | 4 | 15 | 760 |

The standalone control was too weak. None of the 802 positive answers consisted solely of the offered value after normalization. On a stronger untrained comparison, accepting a supported mention even in a longer reply, the learned model gained just 0.19 points, paired 95% interval [0.00, 0.47] across conversations. The extra neural input changed one decision from one error to another. The same cases were correct in both fits, so the paired bootstrap difference is zero in every draw. No improvement over the simple rule is established here. The 500/802 match rate also highlights how often a full mention is absent. A count of all selections recovered cannot be extrapolated to open dialogue.

## Reproduction

Run in the repository root with NumPy, Python 3.12 and the pinned sibling dataset. Verify the packaged models and replay all outputs with the first command. The second also refits. The source extraction step requires the original E37 archive, E41 fixtures and soplang-nlu and is unnecessary for replay.

```bash
bash experiments/e77_open_turn/replay.sh
bash experiments/e77_open_turn/replay.sh --fit
python -m unittest discover -s tests -p 'test_z_open_turn.py'
```

To extract again, use the paths in [replay.sh](replay.sh), set SOPLANG_NLU_ROOT to the sibling reader checkout and run `python experiments/e77_open_turn/issue_data.py`. See [bundles](bundles.json) and [audit](audit.json) for checksums. The additional scorer without E76 is [5,102 bytes](without_net.npz). The reconstructed ZIP with the operation checks occupies 5,981,191 bytes. The repository retains compact deltas and the pinned parent, with complete ZIPs in external storage. No change to the review candidate or public demo.

Regression verification used `python -m unittest discover -s tests -p 'test_*.py'`. All 183 tests passed, including six new tests for provenance, corrections, ambiguous choices, unread turns, snapshot replacement and a refused question. The existing import test still emits a resource warning.
