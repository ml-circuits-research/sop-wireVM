We tested whether toolVSS can link a value to the question that elicited it and make the correct first read.<br>
Supplying the questions improved exact revised assignments from 59.9% to 65.5% of 357 simulations. With autonomous questions, first read success moved from 9.5% to 10.1%.<br>
Retain the evidence for binding under supplied questions. The autonomous gain is inconclusive. Keep the policy and browser demo unchanged.

# Associating answers with their questions

[Original protocol](protocol.md) · [Opportunity](opportunity.json) · [Training](training.json) · [Fits](fit.json) · [Frozen replay](sealed.json) · [Paired results](results.json) · [Decision audit](choices.json) · [Published data](https://github.com/ml-circuits-research/sop-llm-dataset/blob/f45ce65426cff20d7599a579a402f7437017343d/dataset/toolVSS/DISCOURSE.md#question-sources-for-argument-selection)

The outcome of interest is a system that can choose the next question and act on the answer. These two tests end at the first service operation. They give no score for the rest of the dialogue, wording, satisfaction or executed transactions.

## Autonomous outcomes

The historical replay starts from the first user message of every SGD dialogue. A subsequent recorded message is released only after the same plain request on the same service for exactly the same set of fields. An unmatched request ends the replay even if it might be reasonable. A stop means toolVSS issued neither a read nor a question. Only an exact read-only call including its optional arguments can earn credit. The denominator also includes histories outside the permitted action space.

The separate [partial answer simulation](../partial_answers/README.md) combines independent requests. It varies the order of the original whole replies. The agent must ask the joint question, request precisely the remaining fields after each partial answer and then issue the correct read in **every** order. Development has 261 dialogues and 626 orders. Test has 357 dialogues and 850 orders, all on services unseen in training. A single wrong read suffices for an error. This evaluates robustness under a specific assumption about how people respond to combined questions. A different valid route can fail this test.

| Measure and denominator | Parent | Masked | Aligned | Shifted |
|---|---:|---:|---:|---:|
| Historical first read correct, development / 2,482 | 795 | 795 | 803 | 799 |
| Historical wrong read, development / 2,482 | 117 | 119 | 117 | 118 |
| Historical first read correct, test / 4,201 | 1,261 | 1,230 | 1,253 | 1,251 |
| Historical wrong read, test / 4,201 | 187 | 182 | 175 | 177 |
| Simulation first read correct, development / 261 | 60 | 66 | 69 | 28 |
| Simulation any wrong read, development / 261 | 26 | 30 | 24 | 79 |
| Simulation first read correct, test / 357 | 30 | 34 | 36 | 2 |
| Simulation any wrong read, test / 357 | 26 | 37 | 34 | 64 |
| Combined answer in both orders, test / 357 | 82 | 83 | 78 | 78 |

On the historical test, the aligned model achieved 29.83% correct versus the parent's 30.02%, a change of −0.19 percentage points [−0.55, +0.17]. Wrong reads fell from 4.45% to 4.17%. Of the remaining cases, 1,560 had an unmatched question and 1,213 a stop. Just two successes required at least two matched requests. The previous 242 completed paths in the [packaged policy evaluation](../alternative_paths/README.md) had the recorded user observations supplied. Releasing each reply only after earning it is a different task.

On the simulated test, autonomous success was 10.1% versus 9.5% masked, a difference of +0.56 percentage points [−0.84, +2.24]. Against the parent the difference was +1.68 points [−0.56, +3.92] with eight more contexts containing wrong reads [1, 15]. The extension fails the fixed advancement criterion.

## What the supplied questions reveal

In the diagnostic only, the evaluator supplies every required request. If the initial question asks for A and B, and the next supplied request asks only for B, the sequence itself discloses that the previous answer provided A. The evaluator inspects the revised assignment for the reference method if nominated. A missing method fails. The target does not enter inference. Success here is conditional on being given useful questions.

| Exact in every order | Parent | Masked | Aligned | Shifted |
|---|---:|---:|---:|---:|
| Revised arguments, development / 261 | 143 | 173 | 207 | 89 |
| Revised arguments, test / 357 | 201 | 214 | 234 | 39 |
| Final read with requests supplied, development / 261 | 112 | 128 | 160 | 49 |
| Final read with requests supplied, test / 357 | 100 | 92 | 102 | 10 |
| Revised arguments after all four chose the requests, development / 106 | 65 | 83 | 84 | 38 |
| Revised arguments after all four chose the requests, test / 92 | 57 | 63 | 64 | 7 |

The predetermined assignment comparison passes. Aligned gains 34 [23, 46] development and 20 [11, 30] test contexts against masked, and 118 [102, 134] and 195 [177, 213] against shifted. On the post-hoc subset reached by all four policies the advantage over masking shrinks to one [−2, 5] on development and one [−3, 5] on test. Conditioning on successful questioning changes the population. Shifting the questions deliberately introduces false evidence and can hurt more than hiding it.

## Where the autonomous attempts ended

Of 357 test contexts, toolVSS chose the specified opening in 205 (57.4%) and every required follow-up in 92 (25.8%). In 71 (19.9%) at least one of the two assignments was correct in each order, including 64 (17.9%) with the revised assignment correct throughout. The final 36 successes (10.1%) all belong to the latter group.

The [post-hoc audit](audit_choices.py) reruns the final decision only on the 92 reached contexts, checking against the frozen replay. Within the 64, the 28 failures consist of 22 with only stops in failing orders, five with only unmatched questions and one with both. In 14 of the 28, the correct read ranked first on every failing order and the existing error cost alone blocked it. In other contexts the model itself preferred waiting or predicted that no assignment was available. Across all 92, the cost rule blocked only correct reads in 20 dialogues, only wrong ones in seven and both in three. These are local vetoes. Releasing a veto need not complete every order of a dialogue.

**Correction to the frozen protocol.** The opening paragraph transcribed the wrong column. Of the 92 reached contexts, 62 had an exact assignment among the two parent proposals in every order. The figure 51 was the count of selected exact reads in at least one order. See the original [opportunity report](opportunity.json), test, change, offered versus exact_any. The protocol file is retained byte for byte to preserve the fingerprint. This correction concerns the pre-fit description only.

## Controls and reproduction

The parent is the [change policy](../partial_answers/README.md). After any question a new assignment scorer uses the same roles and candidate values. Each candidate has 120 existing features plus 17 indicators of when its witnesses appeared relative to questions for the service and field. Masked sets those 17 inputs to zero in training and evaluation. Aligned keeps the actual source links. Shifted rotates the questions cyclically only for computing those inputs at inference. One question is unchanged by rotation. Questions and the read selector retain their trained weights. New confidence values can affect the final choice. No language model or fresh human labels were used.

Training uses 9,668 original SGD histories and 3,532 additional permutations of independent replies. Among 60,857 role targets, 741 have no available candidate and are masked only during training. Six fits of 25,537 parameters used 624 updates each on the GB10, with three matched starts per arm and averaging of candidate probabilities. Fit records use the inherited names pooled for masked and relative for aligned. The experimental weights remain outside Git. Training uses spaCy-direct and partially cross-fitted upstream models. Evaluation uses rVSS. The paired 95% intervals resample whole dialogues 10,000 times conditional on these fits. Panels have been inspected before.

From the repository root with the sibling dataset and [earlier setup](../partial_answers/README.md#reproduction), verify the published rows, digests and paired results.

~~~bash
source experiments/question_sources/env.sh
python "$XS/score_sources.py" --verify
~~~

A full rebuild requires the upstream caches, models and original SGD data. The last command checks the decision audit from the local fits. New fits can change numerical fingerprints.

~~~bash
source experiments/question_sources/env.sh
python "$XS/inspect_sources.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$XS/prepare_sources.py"
env -u CUDA_VISIBLE_DEVICES python "$XS/fit_sources.py"
python "$XS/replay_sources.py"
python "$XS/score_sources.py"
python "$XS/audit_choices.py"
~~~
