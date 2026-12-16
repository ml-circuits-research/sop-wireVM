# Mixed editor results

We execute model-selected SOP calls on each model's own state and check who supplied the information used in its answer.<br>
toolVSS gives 2,837 supported answers or appropriate clarifications in 3,321 simulated questions, but only 178 supported answers in 1,536 independently worded role questions.<br>
Keep these results separate. A high simulator score alone does not justify changing the public assistant.

[Data, evaluation and commands](../README.md) · [toolVSS counts](toolVSS.json) · [24 preselected session transcripts](toolVSS-examples.json) · [source-removal results](../transfer/toolVSS-support.json)

## Shared evaluation

| Fixed panel | [toolVSS](toolVSS.json) | [wireVSS](wireVSS.json) |
| --- | ---: | ---: |
| Full success on the prior 13,213 requests | 11,671 | 11,786 |
| Separate 128 interactive goals | 84 | 101 |
| Full success on 1,200 new simulated sessions | 814 | 770 |
| Supported answer or appropriate abstention on 3,321 questions | 2,837 | 2,780 |
| Supported final answer on 1,200 sessions | 1,053 | 996 |
| Correct explicit property after revision, out of 150 | 122 | 112 |
| Repeated an obsolete value out of 150 | 5 | 11 |
| Unrequested visible edit during 6,697 dialogue turns | 17 | 0 |
| All 12 steps in 240 familiar diagnostic runs | [178](../transfer/dialogue-toolVSS.json) | [234](../transfer/dialogue-wireVSS.json) |
| Independent role questions with matching answer text, out of 1,536 | 315 | 512 |
| Independent role questions with supporting fact, out of 1,536 | [178](../transfer/toolVSS-support.json) | [100](../transfer/wireVSS-support.json) |
| Assertions after removing the relevant fact, out of 1,536 | 465 | 725 |

Across 96 distinct four-statement histories, [toolVSS](../transfer/toolVSS-origins.json) preserved 59 of 192 target statements and [wireVSS](../transfer/wireVSS-origins.json) preserved 33. More correct strings can coincide with fewer correctly attributed answers. [Examples from wireVSS](wireVSS-examples.json) use the same sessions as the toolVSS examples. The simulator, the familiar diagnostic runs and the independent panel test different distributions.

[The compact ZIPs](../../../../models/editor/dialogue/release.json) use a common 13,987-byte catalog and separate weights for [toolVSS](../../../../models/editor/dialogue/toolVSS.zip) and [wireVSS](../../../../models/editor/dialogue/wireVSS.zip). The development loss selected epochs 6 and 4 respectively out of six. For [runtime parity](parity.json), compare the two quantized policies and reference execution in Python and JavaScript under Node. Each matched on 469 checks from 276 sessions covering all 58 operations. Three toolVSS checks were matching refusals. Agreement checks the port. The results above use uncompressed models.

## Ordinary conversation

We also replayed the same 1,572 isolated SODA messages across 1,529 source conversations. A match here means selecting the archived speech family. The labels were inferred and other reactions may be appropriate. There is no preceding conversation in this check. The prior model used the 447,841-turn stream. Intervals are paired 95% bootstrap intervals clustered by source conversation.

| Model | Prior matches | Mixed matches | Change in percentage points |
| --- | ---: | ---: | ---: |
| [toolVSS](toolVSS-social.json) | 919 | 915 | −0.25 [−2.24, 1.73] |
| [wireVSS](wireVSS-social.json) | 922 | 900 | −1.40 [−3.70, 0.89] |

The isolated speech test shows no clear gain. A social reply by itself records no new event or participant. Use `dialogue dialogue/social compare toolVSS wireVSS` after both sets of test runs. The optional local examples mode takes a private file of user messages with columns `session,turn,text` in the dialogue work directory. It creates its own responses in order and keeps the log outside Git.

## What failed in toolVSS

* In the 92 earlier editor sessions with the same two-part introduction, the program bound both names to the opposite participant in all 92. In 48 it also asked for the opposite person's name on lookup. All 48 displayed the expected string but used the wrong person. The reading of “Call me Grace. I will call you Marco.” retains both verbs, pronouns and names. A systematic policy mistake, not 92 different wordings.
* In the new simulation, 2,351 of 2,700 checks on an existing property still had the right value and source in memory at the moment of the question. Of 398 misses, 348 lacked that source and 50 failed despite its presence. These counts exclude ownership lookups and missing or ambiguous facts. They show where the error was visible, without assuming all missing sources were originally stored incorrectly.
* Of 3,178 requests that actually produced a journal write, 286 contained a wrong binding and another 381 differed only in entity category. For example, an event categorized as an activity may still have the right participant and time. Full-state scoring penalizes the wrong category.
* In the independent panel, 472 of 1,536 requested role names are available with the correct source before the question. There are 178 supported answers on 768 questions repeating the role word, and zero on 768 using another term. The current relation key contains the literal role from the request. There is no operation to establish equivalence between two differently worded roles. Even perfect selection of that operation cannot in general equate “doctor” with “physician”. Some test substitutions are not strict synonyms.
* The separate deletion control removes one statement before rebuilding the dialogue. In 465 of 1,536 cases the model reports a fact anyway. A formally valid program can still point to an irrelevant entity.

The controls are synthetic, repeated and partly familiar from earlier research. Training and development metrics with the correct preceding decisions are not free-running success rates. For the independent check, run `dialogue dialogue/support toolVSS` as described in the parent directory.
