We changed the result while keeping the question fixed, then changed the question while keeping the observations fixed.<br>
On test both selectors completed 114 of 164 groups from text and 164 with the goal supplied. Only 2 of 19 crossed groups passed for both questions from text.<br>
Keep the exact planner. The learned selector added no successes. The destination is the limiting step in this controlled test.

# When do two observations change the right action?

[Protocol committed before scoring](protocol.md) · [Construction](worlds.json) · [Training](fit.json) · [Replay](results.json) · [Audit](audit.json) · [Manifests](manifests.json) · [Published choices and decisions](https://github.com/ml-circuits-research/sop-llm-dataset/tree/9eada2b93077bf4a72bc2043b326e9876db35ac1/dataset/toolVSS)

## The information requirement

Take three whole records A, B and C from the same logged result. On the requested coordinates, A and B agree, A and C disagree. The selector sees either pair after two reads. In the orders B then A and C then A, the last observation is identical. The correct efficient move changes from answer to clarify. Including the other two orders prevents solving it by always reading the other handle last.

The exhaustive [policy check](worlds.py) grants the goal, initial observation, menus and all past actions to every policy. It varies how many observations the selector may use. All possible separating questions count, including those different from the planner's choice. The executor always has the evidence to fill the answer. In **every** group a predetermined question specific to the group suffices if redundant questions are free. In **every** group the earlier observation is necessary to avoid them. The guarantee concerns the action selector with two mandatory reads. It says nothing about how to choose the reads, and does not imply long-term memory.

For a subset, another real request from a different dialogue on the same service reverses the two decisions. This means a selector ignoring the goal also cannot pass the paired test. The transfer is artificial. We never assume we know what a human would say to a new question.

| Selection | Development | Test |
|---|---:|---:|
| Original requests with reference | 1,007 | 1,663 |
| Admissible triples before literal check | 117 | 165 |
| After excluding a literal affected by the change | 115 | 164 |
| Distinct source dialogues | 108 | 162 |
| Services | 11 | 12 |
| Groups admitting a second, reversed goal | 20 | 19 |
| Distinct second requests | 10 | 11 |

## What is learned

The [frozen projection](../effects/linked-results.md) reads the request with rVSS, the public schema and the remaining common disclosures. As in the earlier work, the even half of each split supplies local observations. No test labels or answers train either policy. Private reference fields select groups, define the supplied-goal diagnostic and grade deliveries. This is a selected subset of previously explored splits.

[Training](fit_choice.py) uses the first turn per training dialogue with two distinct leading results. For every supported singleton or pair of fields, replay the choices and keep all shortest successful actions. A total of 534,194 decisions from 13,122 conversations contain 202,317 direct answers and 331,877 clarifications. They reuse tables extensively. A [shared selector](../../wirevm/tools/pair_choice.py) receives just goal membership, presence count and equality per attribute. One 16-unit ReLU layer, a field score and a max-pooled answer score give 97 parameters. Six CPU passes fit every training decision. Repeating the fit reproduced the same 1,343-byte archive. Equality and access to both observations are supplied. The network learns which local change matters given a projection. It never learns how to read the discussion or store an observation.

## Whole groups, all orders and both possible choices

The [replay](replay.py) freezes predicted fields before exposing any result to the selector. Both selectors receive the same two records together. One uses the existing minimum-depth planner, the other uses its learned scores. Neither selects a service. The executor checks every resulting choice separately in a fresh session, consults the source and commits checked circuits through the existing quotation path. The question to the user is a structured field choice. The answer is a list of certified values. No dialogue generation quality is measured.

| Strict success | Development | Test |
|---|---:|---:|
| Planner, original question from text | 82/115 | 114/164 |
| Learned, original question from text | 82/115 | 114/164 |
| Either selector, goal supplied | 115/115 | 164/164 |
| Either selector, original from text on services absent from weight fitting | 16/25 | 84/97 |
| Either selector, both goals from text | 2/20 | 2/19 |
| Either selector, both goals supplied | 20/20 | 19/19 |

Neither selector lost an original question once the projected field set was right. With text, both produced a wrong or partial delivery in at least one presentation for 15 development and 19 test questions. At least one refusal occurred for 19 and 31 respectively. These counts can overlap. Both selectors asked a redundant question in 8 development and 1 test group. No candidate is promoted.

| Original projection | Development | Test |
|---|---:|---:|
| Exact | 82 | 114 |
| Empty | 18 | 31 |
| Strict subset | 1 | 15 |
| Strict superset | 10 | 3 |
| Other mismatch | 4 | 1 |

An initial implementation let the recipient reappear as its own second question. We discarded that run. The corrected [construction](worlds.py) checks distinct dialogue IDs, distinct strings and both reversed relations. An [independent audit](audit.py) reconstructs the direction using projected dictionaries, checks the original utterances and verifies all four presentations per selector.

Of 19 test transfers, 13 original goals and 7 transferred goals were correct, with only 2 common successes. The transferred prompts would have yielded 11 correct projections with their own original disclosures, counting repetitions. Four lost their correct projection when moved. The 11 unique donor prompts yielded 7 correct goals in their own contexts. The corresponding development counts were 14 original and 5 transferred with 2 common, and no changes in transfer. This small reused panel cannot estimate a population success rate.

## Reproduction

Start in sop-wireVM with the [effect caches and original candidate](../effects/README.md), including the development reserve, and the sibling dataset checkout. Raw observations and fitted weights stay in external storage.

~~~bash
source experiments/conditional_navigation/env.sh
python "$NV/worlds.py"
python "$NV/fit_choice.py"
python "$NV/replay.py"
python "$NV/audit.py"
python "$NV/publish_choices.py"
python -m unittest discover -s tests -p 'test_*.py'
~~~
