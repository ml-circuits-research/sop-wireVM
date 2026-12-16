# Is it useful to learn the destination before any action is ready?

Predict an operation from the complete public catalog without supplying a service, prior method or task identifier at entry. Separate two decisions, the next destination and the time to use it. Keep all training turns, including later steps where the last actual method is observed. No dialogue acts or intent annotations. Use all training conversations in Schema-Guided Dialogue with the corrected spaCy-direct readings. Use rVSS for development and test. Train only from scratch.

## Comparison

Each method is represented by public service, method and field descriptors. The dialogue encoder receives causal VSA points of the messages. Include direct word overlap with the public catalog, method structure and relationship to the previous method. No learned service identifier. Both models receive the same observed prefixes, initial weights, losses for timing, data order and update budget. Train twelve passes with AdamW at 0.002, seed 3101. Take the last epoch. Fit a shared ranker of all operations and a readiness probability. Use the top method, and permit a proposal only when the predicted probability of an immediate call is at least one half and the frozen revisable model can supply every required field.

* Immediate training teaches the identity of a method only on the step that produced the call.
* Anticipation teaches that identity on every earlier decision leading up to the next recorded call as well. No call later means no identity target. The timing target stays the same.

No future observation enters a feature. Neither model receives the true service or a subset of the catalog chosen for a dialogue. Freeze choices and candidate arguments on both evaluation populations before scoring. Use the fixed revisable projection even on waiting steps before entry so that missing evidence and the intent choice can be evaluated separately.

## Measures

Primary outcome is predicting the next exact service and method **before** the first call, excluding the step on which it occurs. Report dialogue opening and first-call accuracy separately, early proposals, exact and incorrect whole proposals, complete first calls at the correct turn with no earlier proposal, transactional errors, transfer to unseen services and behavior after entry. Distinguish agreement on a method from whether it is ready. Where the predicted method matches, check whether its selected values already agree with the later call and whether the unresolved required fields first appear literally in later user input. Future changes of mind can make a correct earlier interpretation disagree with the eventual record. No direct claims about what a user ought to have been asked.

Calculate 95% paired intervals over 10,000 whole-dialogue resamples, conditional on the one seed. Both populations have been studied previously. Separately run the archived 5,000 isolated SODA messages with the public test catalog. This is an out-of-context activity measurement. Do not label a proposed operation wrong from its corpus alone. No external execution or demo release.
