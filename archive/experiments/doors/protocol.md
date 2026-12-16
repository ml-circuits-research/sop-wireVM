# Door retrieval inside toolVSS

Use [the handoff at 7580dc28](https://github.com/ml-circuits-research/sop-wireVM/blob/7580dc2864fb82c769332ae604e8a4dbbd457810/experiments/doors/HANDOFF.md). The owner requested a single matcher replacement and a gate on actual responses. Preserve the frozen [E72](../e72_support/README.md) train, calibration, test, controls and earlier splits. The research branch already saw these panels.

## Fit

Keep the existing VSA encoder. Use `data.related` from the research branch to require an identical term or a shared WordNet noun sense for a support label. Preserve the original label alongside the derivative. The relation is available for constructing the training labels. The encoder itself receives the original syntax only. Do not transfer the modified encoder or the control which treats every alternate designation as a match.

Use a single seed 0 for the model. Train on one replayed session per original positive in the v2 training pairs and 4,000 additional sessions from the branch's seeded E72 sampler. Use the remaining pairs as distractor candidates. Match the numbers of earlier user turns in the three evaluations (one or two on controls, three or four on the older panel, seven or eight with E72 fillers). The distribution and content of the training distractors can differ from the evaluation. Keep the branch's 1,024 channels, 128 hidden units and ten training passes. No hyperparameter selection on the reported outcomes.

## Retrieve

Start with E72's frozen dialogue policy, replace only the source matcher. Present the question and earlier user statements in chronological order to DoorVM. Run at most two calls. A stop on the question or a failed route has no source. A tied clause is mapped back to its original sentence and author, then passed through `session.claim`. Require a positive assertion from the reached clause. Never inject the target text or search for an alternate statement after refusal. Use the existing response policy, certified rendering and evidence checks.

Evaluate a second, diagnostic validator with the same trained policy and the same input. The handoff allows `source_match.projected_claim`, which first tries `session.claim`, then also checks reversed name equations. Only the strict validator participates in the decision.

## Decision

Replay all three tasks in [support_eval.py](../e72_support/support_eval.py). Keep the strict matcher only if **all** hold.

* At least 928 of 1,280 paired trials pass with the right answer and source, then no name or citation on removal.
* Fewer than 208 removals produce a value or citation.
* All 160 denials, uncertain statements, reports and actions remain withheld.

Also report corrections, age questions and older memory sessions. Keep a failed implementation, candidate archives and full traces external. A simulated retrieval test has no general chat score.
