# Following a person through a change of topic

We trained two policies on 730,491 requests and executed each session using its own saved facts. Their only conversational inputs are the current request and tool state.<br>
A typed role vocabulary helped when a role was unfamiliar. With the same conversation on the demo board, toolVSS lost all 181 previously grounded single-person answers.<br>
Keep these models for comparison. Vary incidental boards in training and repeat the unchanged tests before considering a public release.

## The same conversation on different boards

The extra [panel](../people.json) uses 48 role terms and two question forms. It has 192 one-person dialogues, 192 two-person dialogues and four negative controls. All rows below use the same 52,555-entry WordNet lookup. In [the intervention](../boards.py) we regenerate only the initial board, with assertions that the sentences, syntax, tool calls, effect traces and expected text are identical. There is no drawing request. Each model runs freely from its initial state.

| Board | [toolVSS](toolVSS-boards.json) correct source / 192 | toolVSS asks correctly / 192 | [wireVSS](wireVSS-boards.json) correct source / 192 | wireVSS asks correctly / 192 |
| --- | ---: | ---: | ---: | ---: |
| Original eight grey nodes | 181 | 179 | 172 | 172 |
| First three of those nodes | 0 | 15 | 172 | 173 |
| Client, API, Cache with demo colours | 0 | 0 | 148 | 141 |
| Empty board | 0 | 0 | 143 | 134 |

For “My lawyer's name is Joyce. My book is red. What is their name?” toolVSS chose `dialog-resolve` with eight nodes. On the demo board it proposed a new relation with role “their”. It had already displayed the correct name when the fact was first given. The intervening board change is sufficient to alter the decision. The training generator always used eight grey nodes on these reference sessions. Other tasks have different scene distributions. This supports testing for a learned shortcut. It does not establish how much of the failure is attributable to training distribution, features or architecture.

## Distinguish earlier mistakes from present decisions

The [toolVSS diagnosis](toolVSS-diagnosis.json) and [wireVSS diagnosis](wireVSS-diagnosis.json) compare the same request from two starting states with no lexical lookup. The verified state comes from the earlier reference actions only. It is unavailable in ordinary use. We credit an explicit self or addressee lookup when it provides the right evidence. A factual answer requires the correct source, entity, property and displayed answer. For ambiguous requests the unresolved field and candidate set must also be correct.

| Task | toolVSS own | toolVSS verified | wireVSS own | wireVSS verified |
| --- | ---: | ---: | ---: | ---: |
| Pronoun questions, 1,080 | 660 | 970 | 550 | 1,039 |
| Write or correct using a pronoun, 240 | 56 | 240 | 204 | 240 |
| Resume after choosing one candidate, 120 | 75 | 113 | 11 | 115 |
| Total, 1,440 | 791 | 1,323 | 765 | 1,394 |

With verified state, 545 toolVSS failures became successes and 13 successes became failures. For wireVSS the counts were 629 and zero. Errors remain even with the right state.

## Independent noun types in the relation tool

For each pair of columns the neural weights are identical. The full session metric checks every executed step. The question metric checks only the final answer and its evidence. Full precision results are separate from the browser checks.

| Measure | [toolVSS](toolVSS.json) | [With types](toolVSS-lexicon.json) | [wireVSS](wireVSS.json) | [With types](wireVSS-lexicon.json) |
| --- | ---: | ---: | ---: | ---: |
| Initial dialogue sessions complete / 1,200 | 720 | 815 | 752 | 781 |
| New reference sessions complete / 1,200 | 525 | 768 | 717 | 726 |
| Grounded reports in the reference sessions / 1,560 | 871 | 1,133 | 989 | 999 |
| Correct pronoun writes / 240 | 56 | 165 | 204 | 205 |
| Correct clarification / 120 | 79 | 103 | 11 | 11 |
| Assertions despite ambiguity or missing person / 240, lower is better | 25 | 16 | 102 | 109 |
| Unrequested edits during reference dialogue / 4,680, lower is better | 1 | 3 | 0 | 0 |

In the separate [toolVSS](toolVSS-people.json) and [wireVSS](wireVSS-people.json) checks on 48 terms, WordNet identified 37 as people. On the original eight-node board, one-person answers rose from 133 to 181 and 134 to 172 out of 192 respectively. Clarifications rose from 124 to 179 and 135 to 172. Wrong factual assertions when two people competed fell from 44 to 12 and 39 to 20. This improvement does not hold consistently across panels.

## Transfer limits

On the earlier memory panel, supported answers for toolVSS went from [179](../transfer/toolVSS-support.json) to [187](../transfer/toolVSS-lexicon-support.json) out of 1,536. For wireVSS they went from [424](../transfer/wireVSS-support.json) to [439](../transfer/wireVSS-lexicon-support.json). Both still score zero on 768 questions that rename the role. Removing the source still produced 182 and 69 factual claims out of 1,536. A type such as “person” by itself cannot establish that two phrases refer to the same person.

Without the lookup, both models completed 11,682 of the original 13,213 requests. On 128 separate editor dialogues toolVSS completed 82 and wireVSS 88. On 1,572 isolated SODA messages [toolVSS](toolVSS-social.json) matched the archived social action 876 times and [wireVSS](wireVSS-social.json) 870 times. These are action labels, not fluency judgments.

## Reproduction and packaging

Follow the [commands](../README.md#reproduction). The jobs `wires`, `probes` and `roles` produce the main, state and vocabulary comparisons, respectively. [toolVSS](toolVSS-fit.json) selected epoch 5 and [wireVSS](wireVSS-fit.json) epoch 3 out of six by development loss. The [regular catalog](../../../../models/editor/references/release.json) and [typed catalog](../../../../models/editor/references/typed/release.json) use byte-identical model archives. The typed catalog adds 282,597 compressed bytes. Both quantized models and reference replay agreed across Python and JavaScript on [516 standard inputs](../checks.json) and [1,352 typed inputs](../people-checks.json). A matching refusal counts as agreement. These are port checks with supplied prior state.

The staged Chromium runs with rVSS and the demo board are recorded for [toolVSS](toolVSS-browser.json) and [wireVSS](wireVSS-browser.json). Both answer Paris in the Rosa example. Other requests trigger social reactions instead of writes. The setup leaves the public website unchanged.
