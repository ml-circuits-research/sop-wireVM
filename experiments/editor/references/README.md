# Pronouns, missing knowledge and clarification

The model identifies a mention in the current request. Tools resolve it against the conversation state and report the basis for the choice.<br>
The [archive check](verification.json) verified 98,482 new or replaced turns. The [Python and JS check](checks.json) initially replayed 516 decisions with prescribed calls.<br>
Keep tool execution, learned decisions and conversational fluency separate when interpreting results.

## What changes

The former `dialog-resume` returned the last subject even when it had an incompatible type. Here a [tool](../../../schemas/tools/references.sop) takes a literal from the current utterance. It returns a typed entity and a `talk.binding` carrying the mention, candidate IDs, selection basis and source turn where known. The [English catalog](../../../worlds/editor/references.sop) contains the grammatical classes. The model chooses the operation and mention. It cannot supply a preselected antecedent to this operation.

* First and second person follow the speaker and listener of the current turn.
* Third person considers established entities of compatible types, excluding the two interlocutors. A unique match suffices. With several matches, the active topic can resolve the reference unless another compatible entity was introduced or updated in that same source turn.
* The resolver never tests whether a candidate has the requested value. An unknown reference cannot receive a write. An ambiguous read keeps a `talk.clarification` with the requested property and competing IDs. A selection or other board edit cannot answer this question.
* `dialog-pick` accepts a role or an active name from the new message. Exactly one candidate must match. It returns the original address, and an ordinary read and report must still supply the answer. This slot is separate from the outstanding request for a missing fact and from a pending board operation.

The [control](../state/control.py) uses stored reader circuits. A friend lives in Rome. Adding a meeting must not turn the meeting into the answer to “Where does she live?” Adding a second person, also named Ada, makes the question ambiguous after the topic changes. Even though only one city is known, the tool must ask. Choosing the shared name is inconclusive. After an intervening board selection, choosing the role restores the question and its source.

## What remains limited

A role is still addressed relative to one parent. Two friends with the same role, complex quoted speech, shifting speakers, multiple simultaneous ambiguous questions and gender agreement are open problems. We infer no gender from names. The current English classes treat “he” and “she” as people, “they” as a person or group, and “it” as nonhuman. Pets referred to as “she”, mixed groups and impersonal “it” can defeat these assumptions. Topic tracking depends on successful tool calls. A purely social acknowledgement may leave no usable entity. An incorrect call can still write a real literal to the wrong person or property.

## Data and measures

The [common dataset](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-reference-v1) has 730,491 supervised training requests, 20,670 development requests and 29,097 test requests. Context-only rows establish state without a training target. The [simulator](sessions.py) added 20,000 training sessions, 600 development sessions and 1,200 test sessions, with equal session counts across ten families. Roles are partitioned by split. All examples use actual readings and executed programs. Generated language comes from templates. No human or LLM grades are used.

Of 197 distinct normalized test utterances for the new resolver, 181 occur somewhere in training. No complete new test prefix through a reporting step recurs verbatim in the new training sessions after normalization. This probes binding when the state changes. It offers little evidence of robustness to novel language. Reader errors are retained alongside the working syntax. We also repeat the independent earlier memory test with and without its supporting statement.

For each candidate we run the policy on its own committed state. Gold programs are executed separately to score the effects. A correct answer requires the right entity, property, finding, source turn and displayed answer. For an ambiguous case we also check the stored question and exact candidate set. A matching string alone does not establish correct resolution. The separate operation and argument measures distinguish tool selection from execution.

## Reproduction

Use the [state stream](../state/) as the parent. Each line submits one Pworker job. Check its exit code before submitting the next one. No language service is required.

```sh
N=experiments/editor
reference_job() { bash "$N/paraphrases/submit.sh" "reference-$1" "$N/conversation_run.py" references "$@"; }
reference_job references/verify --install
reference_job state/control
reference_job replay
reference_job caches
reference_job wires
reference_job probes toolVSS wireVSS
reference_job parity
reference_job language
reference_job probes toolLLM
reference_job score
```

For regeneration from the simulator use `reference_job references/read`, `reference_job references/build` and `reference_job references/build --merge` before verification. The reconstruction path needs only the published CSV modules and parent stream. Model fitting uses fresh weights for both VSS strategies and starts toolLLM from the original FunctionGemma 270M checkpoint. The tokenizer cache rejects the former transcript format. [Input and contract hashes](dataset.json) identify the run.
