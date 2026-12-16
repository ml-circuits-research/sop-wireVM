# Mixed editor results

We execute model-selected SOP calls on each model's own state and check who supplied the information used in its answer.<br>
toolVSS gives 2,837 supported answers or appropriate clarifications in 3,321 simulated questions, but only 178 supported answers in 1,536 independently worded role questions.<br>
Keep these results separate. A high simulator score alone does not justify changing the public assistant.

[Data, evaluation and commands](../README.md) · [toolVSS counts](toolVSS.json) · [24 preselected session transcripts](toolVSS-examples.json) · [source-removal results](../transfer/toolVSS-support.json)

## What failed in toolVSS

* In the 92 earlier editor sessions with the same two-part introduction, the program bound both names to the opposite participant in all 92. In 48 it also asked for the opposite person's name on lookup. All 48 displayed the expected string but used the wrong person. The reading of “Call me Grace. I will call you Marco.” retains both verbs, pronouns and names. A systematic policy mistake, not 92 different wordings.
* In the new simulation, 2,351 of 2,700 checks on an existing property still had the right value and source in memory at the moment of the question. Of 398 misses, 348 lacked that source and 50 failed despite its presence. These counts exclude ownership lookups and missing or ambiguous facts. They show where the error was visible, without assuming all missing sources were originally stored incorrectly.
* Of 3,178 requests that actually produced a journal write, 286 contained a wrong binding and another 381 differed only in entity category. For example, an event categorized as an activity may still have the right participant and time. Full-state scoring penalizes the wrong category.
* In the independent panel, 472 of 1,536 requested role names are available with the correct source before the question. There are 178 supported answers on 768 questions repeating the role word, and zero on 768 using another term. The current relation key contains the literal role from the request. There is no operation to establish equivalence between two differently worded roles. Even perfect selection of that operation cannot in general equate “doctor” with “physician”. Some test substitutions are not strict synonyms.
* The separate deletion control removes one statement before rebuilding the dialogue. In 465 of 1,536 cases the model reports a fact anyway. A formally valid program can still point to an irrelevant entity.

The controls are synthetic, repeated and partly familiar from earlier research. Training and development metrics with the correct preceding decisions are not free-running success rates. For the independent check, run `dialogue dialogue/support toolVSS` as described in the parent directory.
