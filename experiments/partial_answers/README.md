We tested whether toolVSS can adapt the next question to a partial answer, requiring an exact read in every order of disclosure.<br>
The change model succeeded in 30 of 357 test contexts, the original in zero and a simple rule in 35. It lost eight historical completions.<br>
Keep the simulator and the controls. The extra comparison to the prior state has no demonstrated benefit. Leave the candidate and demo unchanged.

# Adapting to the last reply

[Protocol before training](protocol.md) · [Availability](availability.json) · [Training](training.json) · [Fits](fit.json) · [First replay](sealed.json) · [Results](results.json) · [Supplementary protocol](abstention.md) · [Supplementary replay](sealed-stop.json) · [Supplementary results](results-stop.json) · [Data](https://github.com/ml-circuits-research/sop-llm-dataset/blob/e456637aafe96ca08056c3ae0a9c53993ef9fba8/dataset/toolVSS/DISCOURSE.md#learning-from-partial-answers)

## A decision that has to depend on the observation

Among 4,201 test dialogues there are 97 groups that share a literal user history and the same requests through a plain question, with another plain request or a representable read next. In 96 the replies vary. Only six groups have distinct next action shapes after different replies. Two change between a question and a read, four have different next field sets. A read shape ignores argument differences. This counts observed branches, and cannot establish which responses caused the differences. On training, only five of 5,693 plain joint requests on supported kinds of prefix receive a pure INFORM reply covering a nonempty proper subset. Development and test have none under this definition.

Suppose the pending question concerns a set Q. The host has two disjoint, nonempty recorded replies covering A and B with union Q. When A arrives first, a successful policy asks for B. When B arrives first, it must ask for A. A policy blind to the answer has the same observable input on both branches and can get at most one of these actions right. Asking for Q again also fails. With three groups we require all six orderings and two successive updates. A policy can learn to classify missing fields without making a long-range plan. This is a test of a necessary capability.

The [host](replay_pending.py) uses the [earlier independence rule](../independent_requests/README.md) to keep complete messages that deliver distinct sets of fields on one service without overlap with the opening. No examples, unrelated acts or confirmations are allowed before the first read. All fields must fit one joint request, currently up to three. We assume a combined question can elicit just one of the original answers and a subsequent request can elicit another. Wording can still carry presuppositions about order. The host never fabricates a sentence or gives the agent the number or identity of the hidden replies. No language model or new human labels are used. The action is a structured request. No sentence rendering, service execution or later conversation is graded.

## Local state

The [observer](../../wirevm/tools/pending_fields.py) locates the highest-ranked compatible method using the current observations and the agent's own last request. Each requested field has evidence from the existing binding proposals, confidence, lexical overlap with its public description, and counts and probability mass of current witnesses. The change condition subtracts the evidence just before the question on the same contract and records changes of value and witness sets. The current condition masks this additional block. Both conditions can use history through the existing binder.

A shared network scores every nonempty proper subset of requested fields alongside a choice to return to the frozen parent. Permuting the field coordinates permutes the possible subsets. A new request is allowed only when offered by the public menu. The rule control requests the currently unassigned fields with the same constraints. The parent always uses the [Coordinates questioner](../earned_replies/README.md) and the same [packaged read actor](../alternative_paths/README.md).

Training covers 6,283 distinct SGD dialogues. Of 10,165 examples, 5,693 original replies have a weak return-to-parent label. Using 1,500 eligible dialogues, we generate 4,472 distinct partial prefixes, including 3,931 follow-up targets and 541 returns after a final message answering a multi-field question. The simulator uses action metadata for eligibility and grouping. Only user text, its syntax, public contracts and the agent's own requests enter inference. All six small GPU fits used 6,481 parameters and 480 updates, about 27 kB compressed per fit. The fitted files remain outside Git. Average probabilities over three paired starts, with no selection on held panels. Training uses spaCy-direct and earlier partially cross-fitted parents. Evaluation uses rVSS. Intervals use 10,000 paired resamples of whole dialogues and condition on these fits and panels. The original panels have been inspected before.

## Results

Each partial context must pass in **all** disclosure orders. A wrong read or repeated field is counted if observed in **any** order. The first question is chosen by the agent. A separate control grants the first request. The full-answer control gives the messages together in source and reversed order, requiring success in both.

| Contexts | Parent | Unassigned rule | Current | Change |
|---|---:|---:|---:|---:|
| Development correct follow-up questions / 261 | 0 | 66 | 103 | 106 |
| Development exact read after all follow-ups | 0 | 45 | 61 | 60 |
| Development any wrong read | 15 | 23 | 26 | 26 |
| Development full answer together | 94 | 63 | 85 | 83 |
| Test correct follow-up questions / 357 | 0 | 71 | 96 | 92 |
| Test exact read after all follow-ups | 0 | 35 | 28 | 30 |
| Test exact read among three-group contexts / 34 | 0 | 3 | 3 | 3 |
| Test any wrong read | 9 | 21 | 28 | 26 |
| Test asked again about an already supplied field | 0 | 37 | 28 | 34 |
| Test exact read if opening question supplied | 0 | 55 | 51 | 53 |
| Test full answer together | 86 | 51 | 84 | 82 |

The partial-answer comparison against the frozen parent passes in simulation, +60 [47, 73] development and +30 [20, 41] test. The incremental comparison to current evidence fails, −1 [−7, 5] development and +2 [−5, 9] test. Change gets more follow-up sequences right than the simple rule on test, +21 [6, 36], but the difference after the read is −5 [−14, 4]. All 357 test contexts have an opening service absent from training, versus 136 of 261 on development. This shift alone cannot explain the difference between splits.

## How much can the questioner alone do?

There are 626 development replays and 850 test replays. The shared opening succeeds in 192 and 205 contexts respectively. Even supplying every follow-up request, the frozen read actor has these results across permutations of the same whole messages.

| Outcome with the opening matched | Development | Test |
|---|---:|---:|
| Correct read in every order | 83 | 65 |
| Correct in some orders | 42 | 43 |
| Correct in no order | 67 | 97 |

All 65 always-correct test cases also have every required follow-up action in the menu. This is the achievable ceiling with the fixed opening and these read decisions. The current read actor receives user observations separated by silent positions. It never receives the field identities of its own questions. The questioner does. Giving the read actor access to that source of evidence is a separate hypothesis. These counts do not establish a cause for the errors.

## Preservation of historical success

| Original histories | Parent | Rule | Current | Change |
|---|---:|---:|---:|---:|
| Development first read exact / 2,482 | 807 | 756 | 793 | 795 |
| Development wrong read | 119 | 115 | 117 | 117 |
| Test first read exact / 4,201 | 1,269 | 1,231 | 1,260 | 1,261 |
| Test wrong read | 188 | 178 | 187 | 187 |
| Test question with unknown continuation | 1,522 | 1,642 | 1,559 | 1,561 |

The primary extension fails the preservation criterion. On test it loses eight reads [3, 14] and gains none. On isolated SODA messages there is no previous question. The extension is unreachable by construction, leaving the parent’s 109 activations on 5,000 messages. This last number comes from the parent ledger.

One post-hoc replay allows an update only when the parent would stop. Every previous non-stop terminal decision on the original histories was preserved individually. This restores the exact and wrong counts of the parent, including all previous successes on complete answers. On test, Change adds 30 unmatched requests and no successes in the historical evaluation. In partial simulation it succeeds in 28 contexts versus 32 for the rule, with 32 versus 27 contexts containing a wrong read. Development has 47 successes versus 34 for the rule. More continuation has a cost. No variant is promoted.

## Reproduction

Run from the code root with the sibling dataset and the [earlier setup](../earned_replies/README.md#reproduction). The verification commands validate both the numeric rows and their hashes against the frozen replay, recompute every comparison and check preservation of historical paths.

~~~bash
source experiments/partial_answers/env.sh
python "$J/score_pending.py" --verify
python "$J/score_pending.py" --verify --only-stop
~~~

Full rebuilding requires the upstream reading caches, raw SGD archive and parent models. A new fit can give different numerical hashes. Existing dataset versions reject changed records.

~~~bash
source experiments/partial_answers/env.sh
python "$J/availability.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$J/prepare_pending.py"
env -u CUDA_VISIBLE_DEVICES python "$J/fit_pending.py"
python "$J/replay_pending.py"
python "$J/score_pending.py"
python "$J/replay_pending.py" --only-stop
python "$J/score_pending.py" --only-stop
~~~

The complete suite passed 371 tests. The reader reproduced all 990 fixtures. The replay check corrected the redundant-field diagnostic to require overlap with an already delivered field, preserving all actions and outcomes.
