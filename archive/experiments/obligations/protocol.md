# Can toolVSS identify its own missing information?

The trajectory model proposed nearly as many wrong local calls as exact ones. Suppressing every proposal prevents every error. It also makes the system useless. Test the **quality of selection at equal coverage** and separately whether the system identifies what remains to be resolved.

## Information available

Use the first fixed [spaCy-trained model with rVSS inference](../trajectory/reader-results.md), its typed calendar, menus and controls. The experiment begins after the first logged operation. Keep exactly the same proposed movement and value choices. On a locally selected method retain incomplete bindings as well as complete ones. An unresolved required role is a hole. Optional omission is an explicit choice. A tied maximum stays unresolved. There is no external execution.

For training only, split the original training dialogues by the same SHA-256 parity as the binder. Refit the movement and binding models twice, each time on the opposite half, and collect held-out predictions within train. A held-out dialogue cannot contribute to its own weights, type inference or value dictionary. Train the new scorers on these predictions, the available evidence and **the difference from the actual immediately following recorded call**. Use no state, user intent, act labels, human ratings or language model. Test on all previously examined development and test dialogues. Save proposals before comparing with the next call.

A candidate is unresolved at its root if the recorded operation was different or absent. Otherwise its residual set contains every missing, wrong or extra argument role. Learn to estimate exact correctness of the proposed operation and mismatch of individual roles. Inputs can describe movement logits, binder margins, the contract geometry and supporting sources, their age and competition. Exclude service names, role identifiers, raw values, dialogue IDs and reference actions from scorer features. Fit shared trees with the original binder settings. No per-domain thresholds.

## Decision and reporting

* On complete proposals compare the learned estimate with (a) confidence in the movement alone, (b) movement times a product of binder probabilities over selected and omitted roles. This product assumes independence. Include the movement penalty in both controls. The primary comparison is the number of exact proposals at the same **top half** of all complete proposals, versus the product. Report 25%, 75%, the full curve, and results on new services. Break tied rankings by a fixed hash of dialogue and turn. These quotas diagnose ranking, they do not define an online policy.
* At inference expose a proposal only when its learned probability of exact agreement is at least one half, the equal-error-cost choice. Report correct retained and lost, wrong prevented and left, incorrect transactions, entire trajectories, and the number still blocked. An abstention never satisfies a recorded call. This probability is an estimate, never authorization.
* On selected local methods that match the recorded method, whether blocked or complete, test selection of one residual role. Compare the highest learned mismatch score with the weakest binder confidence. Report direct detection on all erroneous sets and separately when exactly one role differs. An unanswered missing argument cannot be claimed as a corrected call. Show also the cost of flagging already correct calls and wrong methods. The logged next call may disagree with a reasonable alternative.
* Use paired 95% intervals over 10,000 resamples of whole conversations. Freeze the full calibration and strongest control before scoring. No checkpoint selection, default policy change, public deployment or service call.

A role identified this way can support a request for evidence. The present test will not claim that a human would have answered such a question, nor replace a missing value with the evaluation reference.
