# Does anticipating the next change help choose an operation?

The current read policy can use a menu derived from the entire prefix. It cannot compare the evidence it has now with what its own selector expected a turn ago. In [the joined first-error records](barrier.json), 590 of 2,185 test read failures on transaction paths had the exact operation under at least one of two interpretations. In 385 more the values were available for their respective roles but an exact combination was absent. In 121 no call was due and in eight a transaction was due. The current selector can change only decisions on the menu it receives.

Use the same 164,982 training decisions in 16,142 dialogues, without historical system words. Use the cached 70 menu features, including evidence, and the existing 2,048-coordinate user syntax point. No new examples or hand labels. Three fits with identical architecture per seed.

* Current. Reset the new recurrent state before each user step. The existing menu is still history-dependent.
* History. Keep the state across the dialogue and optimize the current action.
* Anticipation. Keep the state and also predict, **before seeing the new user message or menu**, whether the next decision will be a wait, an unavailable action or an exact action present. Use a second cross-entropy with unit weight. Predict the same next action as history after reading the message.

All models add a learned prior over the three situations to evidence from the current observation. One score per operation competes with wait and unavailable. A forecast at the first step has no prior observations. This tests a forecast of progress in the available action space, without predicting the next sentence. No intervention changes the user's utterance.

Fit from scratch on the same partially cross-fitted training menus as [observed history](../observed_history/README.md). Training uses the original surface for binding. Held menus use the earlier interpretation from [the priced selector](../request_on_path/risk.md), just as in its published comparison. Use 12 passes, 128 dialogues per batch, AdamW at 0.002, gradient norm at most one. Pair initializations and order for seeds 731, 732 and 733. Report the mean over seeds, never select a seed by score. First seed for independent incremental replay. Use only cached soplang-nlu syntax, spaCy-direct on train and rVSS for evaluation.

## Endpoints

Freeze decisions before scoring. Compare anticipation to history to isolate the additional teaching signal and history to current for the new state. Show the existing selector alongside. The main outcome is exact complete paths with no system words, on development and test. Use 10,000 paired dialogue bootstrap draws over the mean differences. Also report paths with several required calls, correct calls before divergence, wrong reads, wrong transaction proposals and omissions. For interpretation, report forecast log loss against training frequencies and post-observation decision loss. Use the same hidden history only through first divergence for path scores. Report any diagnostic using the full recorded path separately.

Show both the best proposed operation without execution and the [read-only policy](../request_on_path/risk.md) with the same price for every arm. For the latter, compare to the original priced selector using its research criterion on both splits. With all proposals exposed, also compare to the previous 225-path combination. Include visible-history and isolated SODA controls. Any recommendation for an offline research selector applies only in its measured regime. More complete paths, a positive balance and no more wrong transaction proposals are required on both splits. Treat increases of errors on the social panel or regressions with recorded speech as limits on wider use. Do not release a chatbot on this evidence. No live action and no default change.

The original held panels have been inspected repeatedly. Logged user messages can depend on unobserved questions. A matched transcript cannot establish that a policy asked those questions or could elicit the next reply.
