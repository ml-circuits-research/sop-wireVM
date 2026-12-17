# Pronouns, missing knowledge and clarification

The model identifies a mention in the current request. Tools resolve it against the conversation state and report the basis for the choice.<br>
The [archive check](verification.json) verified 98,482 new or replaced turns. The [comparison](comparison/) separates the learned models, state and role vocabulary.<br>
Keep tool execution, learned decisions and conversational fluency separate when interpreting results.

## Current reference operation

The former `dialog-resume` returned the last subject even when it had an incompatible type. Here a [tool](../../../schemas/tools/references.sop) takes a literal from the current utterance. It returns a typed entity and a `dialog.binding` carrying the mention, candidate IDs, selection basis and source turn where known. The [English catalog](../../../worlds/editor/references.sop) contains the grammatical classes. The model chooses the operation and mention. It cannot supply a preselected antecedent to this operation.

* First and second person follow the speaker and listener of the current turn.
* Third person considers established entities of compatible types, excluding the two interlocutors. A unique match suffices. With several matches, the active topic can resolve the reference unless another compatible entity was introduced or updated in that same source turn.
* The resolver never tests whether a candidate has the requested value. An unknown reference cannot receive a write. An ambiguous read keeps a `dialog.clarify` with the requested property and competing IDs. A selection or other board edit cannot answer this question.
* `dialog-pick` accepts a role or an active name from the new message. Exactly one candidate must match. It returns the original address, and an ordinary read and report must still supply the answer. This slot is separate from the outstanding request for a missing fact and from a pending board operation.

The current runtime stores a generated ID independently of the parent and role. Use the [current public edition](../circuits/) for reproduction. The remainder of this file records the earlier reference experiment.

## Historical controls

The [control](../state/control.py) uses stored reader circuits. A friend lives in Rome. Adding a meeting must not turn the meeting into the answer to “Where does she live?” Adding a second person, also named Ada, makes the question ambiguous after the topic changes. Even though only one city is known, the tool must ask. Choosing the shared name is inconclusive. After an intervening board selection, choosing the role restores the question and its source.

## What remains limited

A role is still addressed relative to one parent. Two friends with the same role, complex quoted speech, shifting speakers, multiple simultaneous ambiguous questions and gender agreement are open problems. We infer no gender from names. The current English classes treat “he” and “she” as people, “they” as a person or group, and “it” as nonhuman. Pets referred to as “she”, mixed groups and impersonal “it” can defeat these assumptions. Topic tracking depends on successful tool calls. A purely social acknowledgement may leave no usable entity. An incorrect call can still write a real literal to the wrong person or property.

## Data and measures

The [common dataset](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-reference-v1) has 730,491 supervised training requests, 20,670 development requests and 29,097 test requests. Context-only rows establish state without a training target. The [simulator](sessions.py) added 20,000 training sessions, 600 development sessions and 1,200 test sessions, with equal session counts across ten families. Roles are partitioned by split. All examples use actual readings and executed programs. Generated language comes from templates. No human or LLM grades are used.

Of 197 distinct normalized test utterances for the new resolver, 181 occur somewhere in training. No complete new test prefix through a reporting step recurs verbatim in the new training sessions after normalization. This probes binding when the state changes. It offers little evidence of robustness to novel language. Reader errors are retained alongside the working syntax. We also repeat the independent earlier memory test with and without its supporting statement.

For each candidate we run the policy on its own committed state. Gold programs are executed separately to score the effects. A correct answer requires the right entity, property, finding, source turn and displayed answer. For an ambiguous case we also check the stored question and exact candidate set. A matching string alone does not establish correct resolution. The separate operation and argument measures distinguish tool selection from execution.

## Where a wrong binding starts

[diagnose.py](diagnose.py) repeats 1,440 requests with the same model. Once it uses its own earlier writes and once it starts from the independently verified state immediately before the request. Earlier sentences, the desired call and the reply remain hidden in both trials. The second run is a diagnostic only. It measures how much a correct prior state can change an answer. A model may address an interlocutor directly. We give credit for that route when the subject, evidence, property and reply are correct.

An observed failure was “My tutor is named Rosa.” The model wrote Rosa as an animal. After an unrelated scarf was introduced, “She lives in Paris.” failed because there was no eligible person in state. [The comparison](comparison/) adds one option to the existing relation tool. Before it creates an identity it consults [WordNet 3.1](../../../wirevm/tools/role_types.py) using the [mapping of lexical classes](../../../worlds/k.words/roles/categories.sop). Every noun sense of the role must map to the same supported category. A missing sense, unsupported sense or disagreement leaves the model proposal in place. Established identities take precedence. No other data from WordNet enter the policy. The frozen weights, text, syntax, initial scene and evidence checks stay identical. Only the evaluated tool instances receive the table. Reference replay retains the original independent categories.

We chose this comparison after inspecting errors. Of the seven role and object terms in the main reference simulation, only “tutor” and “scarf” have an unambiguous mapped type. We therefore froze [another panel](people.json) using every role and alias in the previous memory panel before testing the lookup on those examples. The [388 sessions](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-reference-people-test-v1) include 192 with one person, 192 with two and four with no person. After the speaker describes a book, the same two forms of question use singular “their”. When two people are possible we require a clarification with both candidates and the right field. The four negative controls are only a sanity check. Eleven of 48 role words occur in the original simulator's person inventory. The remaining 37 can still occur in other training sources.

## Reproduction

Use the [state stream](../state/) as the parent. Each line submits one Pworker job. Check its exit code before submitting the next one. No language service is required.

```sh
N=experiments/editor
reference_job() { bash "$N/paraphrases/submit.sh" "reference-${1//\//-}" "$N/conversation_run.py" references "$@"; }
reference_job references/verify --install
reference_job state/control
reference_job replay
reference_job world/batches
reference_job world/inputs
reference_job wires
reference_job probes toolVSS wireVSS
reference_job parity
reference_job language
reference_job probes toolLLM
reference_job score
reference_job roles toolVSS wireVSS toolLLM
reference_job typed
```

The separate role comparison expects the local WordNet 3.1 source under `worlds/k.words/roles`. Set `WIREVM_WORDNET` to override its location. The builder checks the source hashes. The optional catalog includes the original license. Use `reference_job references/people prepare` to regenerate the independent panel. To run the browser probe, serve demo/dist on localhost, set `EDITOR_CANDIDATE` to the absolute path of the typed directory and set `PLAYWRIGHT_PATH` to the local playwright-core module. Then use `node experiments/editor/references/browser.mjs http://127.0.0.1:18853/ toolVSS wireVSS`. The probe substitutes the candidate runtime and archives on that local page only.

For regeneration from the simulator use `reference_job references/read`, `reference_job references/build` and `reference_job references/build --merge` before verification. The reconstruction path needs only the published CSV modules and parent stream. Model fitting uses fresh weights for both VSS strategies and starts toolLLM from the original FunctionGemma 270M checkpoint. Inputs are [simulated in memory](../world/) at the start of each fit. [Input and contract hashes](dataset.json) identify the run.
