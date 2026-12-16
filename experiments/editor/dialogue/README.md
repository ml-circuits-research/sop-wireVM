# Dialogue and drawing in one session

This study gives all three editor policies tools for a session graph alongside the drawing.<br>
With prescribed calls, all 15 steps of the [execution control](smoke.py) and all 240 mixed [diagnostic runs](transfer/scripted-dialogue.json) succeed.<br>
Compare learned calls, answers and edits on separate panels before drawing conclusions about fluency.

[Corpus inventory and plan](plan.md) · [Contract](../../../schemas/tools/conversation.sop) · [Provider](../../../wirevm/tools/conversation.py) · [Dialogue terms](../../../worlds/editor/conversation.sop)

## Representation

The two participants are distinct entities. A role relative to an entity can refer to a person, group, place, object, animal, event, activity or concept. The current implementation identifies one referent per parent and role. It can tell a colleague from a manager with the same name. It cannot yet distinguish two colleagues in the same role. Event roles use the same mechanism. Repeated instances of one event need separate identities in a future iteration.

| Decision | Available operations |
|---|---|
| Reference | `relate` links a role with its parent and category. `find` looks up an entity by a supplied name. `resume` uses the conversational topic. |
| Question | `field` constructs a reference to a property. `read`, `test` and `owner` return observations with an answer status. `report` speaks the result. |
| Update | `write`, `correct` and `deny` record a supplied value and its origin. The session keeps the journal and exposes a current view. |
| Follow-up | `ask` opens a question. `pending` exposes its address for a later answer. |
| Social language | The previous learned choice of speech family remains available. The host keeps the diagram tools and their history. |

The 13 new operations share the prefix `tool.dialog-`. Each takes typed references. Source values must occur in the reader input. Correct binding and interpretation remain learned choices. Only the latest active topic and one open conversational question are directly available. Conflicting writes to a stable property need an explicit correction. The present view holds one active value per property. A negative assertion by itself cannot establish a different value. Response forms come from the catalog and deterministic renderers. This stage does not train a general text generator.

## Inputs and splits

The [previous 447,841 supervised requests](../varied/) include text variations and corrected connection targets. We replace old name storage and recall in context and verify that the old SVG hashes stay unchanged. The new synthetic sessions in [scenarios.py](scenarios.py) interleave two ordered sequences of goals. The simulator creates them before reading the language. A separate reference tracks facts, answers and visible effects. Tool execution must reproduce them. The model never sees that reference, the split, the simulator choices or future outcomes.

The previous 13,213 requests and 128 interactive goals stay separate. The previous 240 long runs helped identify the missing capability. Their structures now appear in training, so treat them as regression cases. The 68 human instructions test deletion and recolouring only. The new test sessions alternate role words reserved in the simulator, different sentence patterns, and a value variation condition. Some forms and values are shared. Report actual normalized overlap. These are simulated situations and each family uses recurring patterns. Complete-session scoring is deliberately strict. Report the answer to the last question separately even after earlier mistakes.

## Published records

The [shared data](https://github.com/ml-circuits-research/sop-llm-dataset/tree/d155eb5b/dataset/assistant/editor-dialogue-v1) add 195,067 training turns, 5,700 development turns and 10,609 test turns. The new training messages have 77,746 distinct normalized texts. Of 6,960 distinct additional test texts, 5,372 do not occur in training. Repeated constructions, similar names and roles remain. This is a simulator benchmark.

The [manifest](dataset.json) counts 642,908 supervised training requests, 18,028 development requests and 23,822 test requests. The [replacements](overlay.json) cover 38,405 previous rows, including context. All 249,781 added or recompiled rows match full execution and pass the schema check. Reconstruction from CSV reproduces the entire 725,183-row stream including 40,425 context-only rows. No dialogue session was dropped. Three messages without an rVSS reading have a recorded brainVSS reading, one in training and two in test. The scores apply to this mixed reader path.

[Argument audit](reader-audit.json) checked the boundaries of 237,428 explicit arguments in 171,941 turns. In 87 turns, the required role was embedded in a larger value. These are three distinct normalized questions ending in “with”. The editor retained the original phrase and exposed the individual words. All 87 requests were usable. The [diagnostic copies](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-dialogue-v1/reader-observations) are outside the training loader. This check cannot detect every wrong subject or attachment.

## Evidence for an answer

[The scorer](../grounding.py) separates the string returned by a successful call from the subject, property, source turn, comparison value and observation used by the reporting tool. Grounded means matching that evidence and the normalized answer without changing facts in the process. Two people can live in the same city. Using the wrong person's city then passes the string check and fails the evidence check. Tests also cover stale values after a correction. For a closed question and a known prior value, the label is evaluated relative to the task's active fact. Unknown and ambiguous lookups must abstain or clarify. Count unsupported factual answers among factual answers and wrong writes among turns with writes. An off-topic social reply is a missed task, outside the factual-answer denominator.

For the graph, an assertion carries the speaker and source turn number. Source text is available in session history. This audit checks the resolved subject and value against reference facts. It does not establish that every word in a social reply has evidence. The old name examples inherit their original annotations. Current name-generation probes include trained wording and cannot establish performance on unconstrained English.

A refused call retains the VM index. When checking evidence, map each committed turn back to its position in the actual user history before comparing source indices. A previous uncommitted turn must not invalidate the next correct source. Re-evaluating toolVSS after this correction changed four evidence scores across 23,822 requests with no change to the programs, displayed responses or refusals. The report separates an error confined to an entity's category from an error in the actual fact binding. For property questions it also distinguishes a missing source before the question from a failure to use an available source.

## Transfer and source removal

A [previously frozen set](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/toolVSS/semantic-memory-v1) has 768 synthetic cases with 24 role pairs. It tests two owners, different assignments and word order, and alternative role names. Some alternatives are broader or context-dependent, for example “sibling” for “brother”. The test uses the original pairing convention. Seven of the 768 distinct [input strings](transfer/support-inputs.json) occur in normalized form in training. No complete case from this panel was explicitly added to the training stream.

Each question starts from the same four recorded statements, independently for the two owners. The model proposes its own calls, and the next request sees the results. A supported answer must read the expected name from the person connected to the right owner, use the original source turn and leave the journal and drawing intact. Repeat each question with that one statement removed and count factual reports separately from explicit unknowns, refusals and other replies. This gives 1,536 questions with evidence and 1,536 without. The same histories appear in multiple cases. These are regression diagnostics.

## Run

This is the historical graph experiment. Reproduce the original training code at [36fecb9c](https://github.com/ml-circuits-research/sop-wireVM/tree/36fecb9c/experiments/editor/dialogue). For new training follow the [current input contract](../references/).

Activate the project Python environment and start from the repository root. Use the verified caches described under [varied](../varied/). The input files, traces and work directories for each version are separate. Set the editor environment before checking registration.

```sh
WIREVM_EDITOR_VERSION=2 WIREVM_EDITOR_DIALOGUE=1 python3 -m wirevm.teach contract schemas/tools/conversation.sop --plugin wirevm.tools.editor
python3 -m unittest discover -s tests -p 'test_conversation.py'
N=experiments/editor
submit() { bash "$N/paraphrases/submit.sh" "$@"; }
dialogue() { submit "conversation-$1" "$N/conversation_run.py" "$@"; }
```

Each submit returns a job ID. Wait for success after each dependency.

| Step | Command |
| --- | --- |
| Frozen inputs of previous version | `submit dialogue-export "$N/varied_run.py" dialogue/source` |
| Recompile prior sessions | `dialogue dialogue/migrate` |
| Generate and read scenarios | `dialogue dialogue/prepare` |
| Execute, check independent goals, retain failures | `dialogue dialogue/compile` |
| Check SOP World and replay changed sessions, publish CSV modules | `dialogue dialogue/assemble` |
| Publish changed historical sessions and verify reconstruction | `dialogue dialogue/rebuild --publish` |
| Audit original argument boundaries | `dialogue dialogue/reader_audit` |
| Prepare identical supervision | `dialogue caches` |
| Freeze the independent role test inputs | `dialogue dialogue/support prepare` |
| Train and evaluate wire policies | `dialogue wires` |
| Fine-tune and evaluate FunctionGemma | `dialogue language` |
| Check JavaScript replay and both quantized policies | `dialogue parity` |
| Check provenance and remove the source for each question | `dialogue dialogue/support toolVSS` and repeat with wireVSS and toolLLM |
| Count each distinct statement in context once | `dialogue dialogue/source_audit toolVSS` after the source-removal run |
| Compare and time all policies | `dialogue score` |

To use the published data, start from the combined earlier stream described in [varied](../varied/) and export its test inputs as above. Run `dialogue dialogue/rebuild --install` instead of the migration, scenario generation, assembly and publication steps. This verifies each file, the unchanged text and SVG on replacements, and the final stream SHA-256 before installing the local cache.

FunctionGemma uses two passes of 10,046 optimizer updates each. Each pass covers 642,908 supervised requests and 19,746,711 supervised output tokens. For memory, split a batch above 17,152 padded positions or 2,700 supervised positions into parts. Weight each part by its share of supervised tokens before a single combined gradient clip and update. Keep the split, order and full token sequences unchanged. Earlier controls fit without this split.

The new version is isolated with `WIREVM_EDITOR_DIALOGUE=1`. A Python control passing says nothing about the installed browser version.
